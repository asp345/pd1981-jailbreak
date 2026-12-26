/* spwin.c — find this thread's kernel stack top (T0) via perf SP/x29 sampling.
 *
 * CONFIG_VMAP_STACK=y -> kernel stack is a 16 KiB, 16 KiB-aligned vmalloc area.
 * Every SP/x29 sample taken while in a syscall belongs to that stack, so
 *   T0 = (sample & ~0x3fff) + 0x4000
 * gives the stack top.  We then use T0 - 0x3000 as a zeroed writable scratch
 * page for the fake rt_mutex (fake_lock).
 */
#define _GNU_SOURCE
#include <errno.h>
#include <linux/perf_event.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

static uint64_t ring_u64(const uint8_t *ring, uint64_t size, uint64_t pos)
{
    uint64_t v, off = pos & (size - 1);
    if (off + 8 <= size) memcpy(&v, ring + off, 8);
    else { uint8_t b[8]; uint64_t f = size - off; memcpy(b, ring + off, f); memcpy(b + f, ring, 8 - f); memcpy(&v, b, 8); }
    return v;
}

int main(void)
{
    int reg = 31; /* SP */
    struct perf_event_attr a;
    memset(&a, 0, sizeof(a));
    a.type = PERF_TYPE_SOFTWARE;
    a.size = sizeof(a);
    a.config = PERF_COUNT_SW_CPU_CLOCK;
    a.sample_period = 50;
    a.sample_type = PERF_SAMPLE_IP | PERF_SAMPLE_REGS_INTR;
    a.sample_regs_intr = 1ULL << 31;
    a.disabled = 1;
    a.exclude_user = 1;
    a.exclude_hv = 1;

    int fd = (int)syscall(__NR_perf_event_open, &a, 0, -1, -1, 0);
    if (fd < 0) {
        reg = 29; /* x29 fallback */
        a.sample_regs_intr = 1ULL << 29;
        fd = (int)syscall(__NR_perf_event_open, &a, 0, -1, -1, 0);
    }
    if (fd < 0) { printf("perf_event_open failed: %s\n", strerror(errno)); return 1; }
    printf("using reg %d\n", reg);

    long ps = sysconf(_SC_PAGESIZE);
    size_t msz = (size_t)ps * 65;
    struct perf_event_mmap_page *m = mmap(NULL, msz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (m == MAP_FAILED) return 1;

    ioctl(fd, PERF_EVENT_IOC_RESET, 0);
    ioctl(fd, PERF_EVENT_IOC_ENABLE, 0);
    for (int i = 0; i < 40000; i++) {
        unsigned u = 0;
        syscall(__NR_futex, &u, 1 /*FUTEX_WAKE*/, 1, NULL, NULL, 0);
        syscall(__NR_gettid);
    }
    ioctl(fd, PERF_EVENT_IOC_DISABLE, 0);
    __sync_synchronize();

    uint64_t head = m->data_head, tail = m->data_tail;
    uint8_t *ring = (uint8_t *)m + m->data_offset;
    uint64_t rs = m->data_size;
    unsigned long cand[64]; int cnt[64]; int n = 0, nsamp = 0;
    memset(cnt, 0, sizeof(cnt));

    while (tail + sizeof(struct perf_event_header) <= head) {
        struct perf_event_header h;
        uint64_t off = tail & (rs - 1);
        if (off + sizeof(h) <= rs) memcpy(&h, ring + off, sizeof(h));
        else { uint8_t b[sizeof(h)]; size_t f = rs - off; memcpy(b, ring + off, f); memcpy(b + f, ring, sizeof(h) - f); memcpy(&h, b, sizeof(h)); }
        if (h.size < sizeof(h) || tail + h.size > head) break;
        if (h.type == PERF_RECORD_SAMPLE) {
            uint64_t pos = tail + sizeof(h);
            uint64_t ip = ring_u64(ring, rs, pos); pos += 8;
            uint64_t abi = ring_u64(ring, rs, pos); pos += 8;
            uint64_t v = ring_u64(ring, rs, pos);
            nsamp++;
            if (!abi || v < 0xffffff8000000000ULL || v > 0xffffffffffffff00ULL) continue;
            int k; for (k = 0; k < n; k++) if (cand[k] == v) { cnt[k]++; break; }
            if (k == n && n < 64) { cand[n] = v; cnt[n] = 1; n++; }
            (void)ip;
        }
        tail += h.size;
    }
    printf("samples=%d distinct=%d\n", nsamp, n);
    int best = -1;
    for (int k = 0; k < n; k++) {
        printf("  v=0x%lx hits=%d  T0=0x%lx\n", cand[k], cnt[k], (cand[k] & ~0x3fffULL) + 0x4000ULL);
        if (best < 0 || cnt[k] > cnt[best]) best = k;
    }
    if (best >= 0) {
        unsigned long t0 = (cand[best] & ~0x3fffULL) + 0x4000ULL;
        printf("BEST v=0x%lx T0=0x%lx  fake_lock_suggest=0x%lx\n", cand[best], t0, t0 - 0x3000);
    }
    return 0;
}
