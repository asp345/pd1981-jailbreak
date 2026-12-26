@echo off
chcp 65001 >nul
rem auto_root.bat - PC-side loop: after each boot, run ksu_jb.sh until KernelSU jailbreak mode is up.
rem   usage: double-click (device connected via USB, USB debugging authorized)
rem   needs on device /data/local/tmp: gl34, sud, kotool, ksud.real, ksud_bridge, ksu,
rem                                    ksu_dev_ok_34.ko, syms34.txt, ksu_jb.sh
setlocal enabledelayedexpansion

:loop
echo [*] waiting for device...
adb wait-for-device

:waitboot
for /f "tokens=*" %%i in ('adb shell getprop sys.boot_completed 2^>nul') do set BOOT=%%i
if not "!BOOT!"=="1" (
  timeout /t 2 /nobreak >nul
  goto waitboot
)
echo [*] boot complete - running ksu_jb.sh (takes ~2-3 min)
adb shell "sh /data/local/tmp/ksu_jb.sh"
set RC=%errorlevel%
if "%RC%"=="0" goto done
echo [!] attempt failed (rc=%RC%) - rebooting and retrying...
adb reboot
timeout /t 15 /nobreak >nul
goto loop

:done
echo [+] KernelSU jailbreak mode ready
adb shell "cd /data/local/tmp && ./ksu -c id"
pause
