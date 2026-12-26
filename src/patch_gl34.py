import io

s = open('gl34.c', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'

anchor = 'static int solve_kaslr(unsigned long forced)'
if 'probe_self_stack_top(void)' + nl + '{' not in s:
    fn = '''/* probe_self_stack_top: perf-sample this thread's kernel SP, return 16K-aligned stack top */
static unsigned long probe_self_stack_top(void)
{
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
        a.sample_regs_intr = 1ULL << 29;
        fd = (int)syscall(__NR_perf_event_open, &a, 0, -1, -1, 0);
    }
    if (fd < 0) { printf("[stackfl] perf_event_open errno=%d\\n", errno); return 0; }
    long ps = sysconf(_SC_PAGESIZE);
    size_t msz = (size_t)ps * 65;
    struct perf_event_mmap_page *m = mmap(NULL, msz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (m == MAP_FAILED) { close(fd); return 0; }
    ioctl(fd, PERF_EVENT_IOC_RESET, 0);
    ioctl(fd, PERF_EVENT_IOC_ENABLE, 0);
    for (int i = 0; i < 40000; i++) {
        unsigned u = 0;
        syscall(__NR_futex, &u, 1, 1, NULL, NULL, 0);
        syscall(__NR_gettid);
    }
    ioctl(fd, PERF_EVENT_IOC_DISABLE, 0);
    __sync_synchronize();
    uint64_t head = m->data_head, tail = m->data_tail;
    uint8_t *ring = (uint8_t *)m + m->data_offset;
    uint64_t rs = m->data_size;
    unsigned long best = 0; int bestn = 0;
    unsigned long cand[32]; int cnt[32]; int n = 0;
    memset(cnt, 0, sizeof(cnt));
    while (tail + sizeof(struct perf_event_header) <= head) {
        struct perf_event_header h;
        uint64_t off = tail & (rs - 1);
        if (off + sizeof(h) <= rs) memcpy(&h, ring + off, sizeof(h));
        else { uint8_t b[sizeof(h)]; size_t f = rs - off; memcpy(b, ring + off, f);
               memcpy(b + f, ring, sizeof(h) - f); memcpy(&h, b, sizeof(h)); }
        if (h.size < sizeof(h) || tail + h.size > head) break;
        if (h.type == PERF_RECORD_SAMPLE) {
            uint64_t pos = tail + sizeof(h);
            pos += 8;
            uint64_t abi = ring_u64(ring, rs, pos); pos += 8;
            uint64_t v = ring_u64(ring, rs, pos);
            if (abi && v >= 0xffffff8000000000ULL && v < 0xffffffffffffff00ULL) {
                int k; for (k = 0; k < n; k++) if (cand[k] == v) { cnt[k]++; break; }
                if (k == n && n < 32) { cand[n] = v; cnt[n] = 1; n++; }
            }
        }
        tail += h.size;
    }
    munmap(m, msz); close(fd);
    for (int k = 0; k < n; k++) if (cnt[k] > bestn) { bestn = cnt[k]; best = cand[k]; }
    if (!best) { printf("[stackfl] no SP sample\\n"); return 0; }
    unsigned long t0 = (best & ~0x3fffUL) + 0x4000UL;
    printf("[stackfl] sp=0x%lx hits=%d T0=0x%lx\\n", best, bestn, t0);
    return t0;
}

'''.replace('\n', nl)
    s = s.replace(anchor, fn + anchor, 1)

# main: after solve_kaslr success block, add stackfl handling (insert before the voff comment)
mark = '    /* 允许用不同 voff'
assert mark in s
ins = ('    if (g_stackfl) {' + nl +
       '        unsigned long t0 = probe_self_stack_top();' + nl +
       '        if (t0) {' + nl +
       '            g_fladdr = t0 - 0x3000UL;' + nl +
       '            printf("[stackfl] fake_lock=0x%lx (T0-0x3000)\\n", g_fladdr);' + nl +
       '        }' + nl +
       '    }' + nl)
if 'g_fladdr = t0 - 0x3000UL' not in s:
    s = s.replace(mark, ins + mark, 1)

old2 = 'g_fake_lock = LINK_INIT_STACK + g_slide + 0x100UL + g_floff;'
assert old2 in s
s = s.replace(old2, 'g_fake_lock = g_fladdr ? (g_fladdr + g_floff) : (LINK_INIT_STACK + g_slide + 0x100UL + g_floff);', 1)

old3 = 'else if (!strcmp(argv[i], "--floff") && i + 1 < argc) { g_floff = strtoul(argv[++i], NULL, 0); }'
assert old3 in s
if '"--stackfl"' not in s:
    s = s.replace(old3, old3 + nl + '        else if (!strcmp(argv[i], "--stackfl")) g_stackfl = 1;', 1)

open('gl34.c', 'w', encoding='utf-8', newline='').write(s)
print('patched ok')
