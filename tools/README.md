# tools/ — .34 재구성 스크립트

이 스크립트들은 작업 당시 `tmp/` 에서 실행했다 (상대경로 기준).

전제 파일 (`tmp/` 에 두었던 것):
- `vmlinux_34.elf` — `vmlinux-to-elf kernel.bin vmlinux_34.elf` 로 생성 (base 0xffffff8008080000)
- `assets/pkg/ko/ksu_dev_ok.ko` — PD1981-OneKey.apk v1.3.2 에서 추출
- `assets/pkg/ko/syms_static.txt` — 同上 (.30 주소 152개)

| 스크립트 | 하는 일 |
|---|---|
| `extract_onekey.py` | `PD1981-OneKey.apk` → `assets/pkg/...` 추출 (zip 경로에 `\` 가 섞여 있어 수동 처리) |
| `crc_all.py` | `.34` 의 `__ksymtab`/`__ksymtab_gpl` + `__kcrctab`/`__kcrctab_gpl` 을 파싱해 `crc34_all.json` 생성, ko `__versions` 142개와 비교 → mismatch 50개 출력 |
| `crc_parse.py` | 초기 버전 (ksymtab 만, rel-crc 가정으로 한 번 틀렸던 기록용) |
| `make_syms34.py` | `syms34.txt` (.34 주소, `__set_fixmap` 은 0xffffff80080ab3b0 고정) 생성 + `ksu_dev_ok_34.ko` (`__versions` CRC 패치) 생성 |

실행 순서 (tmp/ 에서):

```sh
python extract_onekey.py          # assets/pkg/...
python crc_all.py                 # crc34_all.json + mismatch 50
python make_syms34.py             # syms34.txt + ksu_dev_ok_34.ko
```

패치 후 배포/사용:
```sh
kotool reloc ksu_dev_ok_34.ko syms34.txt <slide> su_rt.ko
```
