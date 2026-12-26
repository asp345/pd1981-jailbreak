package com.pd1981.jb;

import android.app.Activity;
import android.content.pm.PackageManager;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.ParcelFileDescriptor;
import android.text.method.ScrollingMovementMethod;
import android.util.TypedValue;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;

import moe.shizuku.server.IRemoteProcess;
import moe.shizuku.server.IShizukuService;
import rikka.shizuku.Shizuku;

/**
 * PD1981 JB — iQOO Neo3 (V1981A / PD1981) 8.17.34 one-button app.
 *
 * The app itself is only a remote control: it asks Shizuku (which runs as shell, uid 2000)
 * to execute /data/local/tmp/ksu_jb.sh, the same script that works over adb shell.
 *
 *  ① Shizuku 권한 요청  → Shizuku 弹窗里点允许
 *  ② 실행               → ksu_jb.sh (slide → sig_enforce → euidw/permissive → capw → insmod → ksud)
 *
 * 앱 자체(uid 10xxx, untrusted_app)로는 SELinux 정책(neverallow: selinuxfs 쓰기, perf_event)이
 * 막고 있어서 반드시 Shizuku(shell)를 거쳐야 한다.
 */
public class MainActivity extends Activity {

    private static final int REQ_PERM = 1;
    private static final String D = "/data/local/tmp";
    private static final String SCRIPT = D + "/ksu_jb.sh";

    private final Handler ui = new Handler(Looper.getMainLooper());
    private TextView status;
    private TextView log;
    private Button btnRun;
    private volatile boolean running = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = dp(12);
        root.setPadding(pad, pad, pad, pad);
        root.setBackgroundColor(0xFF101418);

        TextView title = new TextView(this);
        title.setText("PD1981 JB — KernelSU jailbreak (8.17.34)");
        title.setTextColor(0xFFFFFFFF);
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        root.addView(title);

        status = new TextView(this);
        status.setTextColor(0xFF9CCC65);
        status.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        status.setPadding(0, dp(6), 0, dp(6));
        root.addView(status);

        Button btnGrant = new Button(this);
        btnGrant.setText("① Shizuku 권한 요청");
        btnGrant.setOnClickListener(v -> onGrant());
        root.addView(btnGrant);

        btnRun = new Button(this);
        btnRun.setText("② 실행 — KernelSU jailbreak");
        btnRun.setOnClickListener(v -> onRun());
        root.addView(btnRun);

        TextView hint = new TextView(this);
        hint.setText("재부팅 후에는 Shizuku 를 먼저 시작해야 합니다\n(Shizuku 앱 → 무선 디버깅 또는 root 로 시작)");
        hint.setTextColor(0xFF888888);
        hint.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
        root.addView(hint);

        ScrollView sv = new ScrollView(this);
        log = new TextView(this);
        log.setTextColor(0xFFDDDDDD);
        log.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11);
        log.setTypeface(Typeface.MONOSPACE);
        log.setMovementMethod(new ScrollingMovementMethod());
        sv.addView(log);
        root.addView(sv, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        setContentView(root);

        Shizuku.addRequestPermissionResultListener((requestCode, grantResult) -> {
            append("Shizuku 권한 결과: " + (grantResult == PackageManager.PERMISSION_GRANTED ? "허용 ✓" : "거부"));
            refreshStatus();
        });

        refreshStatus();
    }

    @Override
    protected void onResume() {
        super.onResume();
        refreshStatus();
    }

    private int dp(int v) {
        return (int) (v * getResources().getDisplayMetrics().density);
    }

    private boolean granted() {
        try {
            return Shizuku.pingBinder()
                    && Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED;
        } catch (Throwable t) {
            return false;
        }
    }

    private void refreshStatus() {
        String s;
        try {
            if (!Shizuku.pingBinder()) s = "Shizuku: 실행 중 아님 — Shizuku 앱에서 먼저 시작하세요";
            else if (granted()) s = "Shizuku: 실행 중 ✓ · 권한 허용됨 ✓";
            else s = "Shizuku: 실행 중 ✓ · 권한 없음 (① 을 누르세요)";
        } catch (Throwable t) {
            s = "Shizuku 상태 오류: " + t;
        }
        final String fs = s;
        ui.post(() -> status.setText(fs));
    }

    private void onGrant() {
        try {
            if (!Shizuku.pingBinder()) {
                append("! Shizuku 가 실행 중이 아닙니다 — Shizuku 앱에서 먼저 시작하세요");
                return;
            }
            if (granted()) {
                append("Shizuku 권한 이미 허용됨");
                return;
            }
            Shizuku.requestPermission(REQ_PERM);
            append("Shizuku 권한 요청 창이 떴습니다 — 허용을 누르세요");
        } catch (Throwable t) {
            append("grant err: " + t);
        }
    }

    private void onRun() {
        if (running) return;
        if (!granted()) {
            append("! 먼저 ① Shizuku 권한을 허용하세요");
            onGrant();
            return;
        }
        running = true;
        new Thread(() -> {
            try {
                ensureFiles();
                append("==== ksu_jb.sh 실행 ====");
                execStream("sh " + SCRIPT);
                append("==== 종료 ====");
                append(execCapture("cd " + D + " && ./ksu -c id 2>&1 | head -1"));
            } catch (Throwable t) {
                append("err: " + t);
            } finally {
                running = false;
            }
        }).start();
    }

    private InputStream fd(ParcelFileDescriptor pfd) {
        return new FileInputStream(pfd.getFileDescriptor());
    }

    /** Shizuku(shell) でコマンドを実行し、出力をリアルタイムに表示 */
    private void execStream(String cmd) throws Exception {
        IBinder b = Shizuku.getBinder();
        IShizukuService svc = IShizukuService.Stub.asInterface(b);
        IRemoteProcess rp = svc.newProcess(new String[]{"sh", "-c", cmd}, null, null);
        BufferedReader r = new BufferedReader(new InputStreamReader(fd(rp.getInputStream())));
        String line;
        while ((line = r.readLine()) != null) append(line);
        rp.waitFor();
    }

    /** 出力を全部集める（短いコマンド用） */
    private String execCapture(String cmd) throws Exception {
        IBinder b = Shizuku.getBinder();
        IShizukuService svc = IShizukuService.Stub.asInterface(b);
        IRemoteProcess rp = svc.newProcess(new String[]{"sh", "-c", cmd}, null, null);
        BufferedReader r = new BufferedReader(new InputStreamReader(fd(rp.getInputStream())));
        StringBuilder sb = new StringBuilder();
        String line;
        while ((line = r.readLine()) != null) sb.append(line).append('\n');
        rp.waitFor();
        return sb.toString();
    }

    /** /data/local/tmp/ksu_jb.sh 가 없으면 assets 를 꺼내서 shell 로 복사 */
    private void ensureFiles() throws Exception {
        if (execCapture("test -f " + SCRIPT + " && echo yes").contains("yes")) return;
        append("assets → " + D + " 복사 중...");
        File ext = getExternalFilesDir(null);
        String[] names = getAssets().list("");
        if (names == null) return;
        for (String n : names) {
            InputStream in = getAssets().open(n);
            File f = new File(ext, n);
            FileOutputStream o = new FileOutputStream(f);
            byte[] buf = new byte[65536];
            int k;
            while ((k = in.read(buf)) > 0) o.write(buf, 0, k);
            o.close();
            in.close();
            execCapture("cp " + f.getAbsolutePath() + " " + D + "/" + n + " && chmod 755 " + D + "/" + n);
            append("  " + n);
        }
    }

    private void append(String s) {
        ui.post(() -> {
            log.append(s + "\n");
            int off = log.getLayout() == null ? 0
                    : log.getLayout().getLineTop(log.getLineCount()) - log.getHeight();
            if (off > 0) log.scrollTo(0, off);
        });
    }
}
