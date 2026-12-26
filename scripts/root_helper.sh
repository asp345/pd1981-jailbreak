#!/system/bin/sh
# root_helper.sh — runs with euid=0 (from gl34 --euidw --permissive --rootcmd)
D=/data/local/tmp
echo "start uid=$(id -u) euid=$(id -u) $(date)" > $D/root_helper.done

# 1) dump the boot partition via the whole-disk node (sde11 start=1413168 sectors, size=196608)
dd if=/dev/block/sde of=$D/boot_34.img bs=4096 skip=176646 count=24576 2>$D/dd2.err
echo "dd_rc=$?" >> $D/root_helper.done
sync

# 2) persistent root command queue: adb shell writes /data/local/tmp/rootcmd.sh
( while true; do
    if [ -f $D/rootcmd.sh ]; then
      mv $D/rootcmd.sh $D/rootcmd.run
      sh $D/rootcmd.run > $D/rootcmd.out 2>&1
      echo "__DONE__" >> $D/rootcmd.out
      sync
    fi
    sleep 1
  done ) &
echo "helper_pid=$!" >> $D/root_helper.done
