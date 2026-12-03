"""Cầu nối app → Claude Code trên PC (Hào chốt 03/12: app tự gọi Claude ở các bước cần AI, không cần khoá API riêng).
Khi agent dừng "CHỜ CLAUDE …" (chia cảnh + vai chữ, mô tả ảnh kho, học mẫu, sửa theo góp ý), máy chủ app gọi hàm goi():
- ghi việc cần làm ra projects/<tên>/build/VIEC-CLAUDE.md (tiếng Việt, đủ ngữ cảnh);
- chạy `claude -p "<câu ngắn ASCII>"` trong thư mục repo (đọc được CLAUDE.md, skill), CHỈ cho Read/Write/Edit/Glob/Grep:
  không chạy lệnh, không lên mạng; câu lệnh ASCII để qua cmd.exe trên Windows không lỗi dấu/xuống dòng;
- ghi nhật ký build/claude.log. Kết quả do Claude viết vẫn phải qua các bước kiểm của agent (kiem_ban, doi_chieu): sai là agent dừng lại.
Không có lệnh `claude` (chỉ dùng Claude trong Anti): app hiện cách nhờ tay rồi bấm "Chạy tiếp".
Chạy tay:  python scripts/goi_claude.py projects/<tên> "<việc>"   ·   tự kiểm: --tu-kiem"""
import os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))  # video-studio
REPO = os.path.abspath(os.path.join(ROOT, ".."))   # gốc repo: Claude đọc CLAUDE.md + .claude/skills ở đây
CONG_CU = "Read,Write,Edit,Glob,Grep"


def lenh():
    """Đường dẫn lệnh claude (CLAUDE_BIN đặt riêng được, vd để thử), None nếu máy không có."""
    return os.environ.get("CLAUDE_BIN") or shutil.which("claude")


def viet_viec(pj, viec):
    ten = os.path.basename(os.path.abspath(pj))
    rel = os.path.relpath(os.path.abspath(pj), REPO).replace("\\", "/")
    noi_dung = f"""# Việc cho Claude (app gọi tự động, {time.strftime('%Y-%m-%d %H:%M')})

Dự án: `{rel}` (tên `{ten}`). Lệnh chạy trong `video-studio/`. Làm đúng skill `agent-video` (`.claude/skills/agent-video/SKILL.md`)
và quy trình chuẩn `docs/02-quy-trinh/QUY-TRINH-CHUAN.md`; đọc `docs/04-thu-vien/GHI-NHO-NGHIEM-THU.md` trước.

## Việc agent đang chờ
{viec}

## Quy tắc bắt buộc
- KHÔNG đoán: chữ/số hiện trên video phải là lời đã nói (build/LOI-NOI.md) hoặc nguồn đã duyệt; số liệu phải có `nguon`. Không chắc thì bỏ vai đó.
- Người nói có thể không phải Hào: tên theo ghi âm. Không thêm thương hiệu Hào Sky Land trừ khi meta.thuong_hieu đã có.
- Mô tả ảnh: ghi đúng những gì NHÌN THẤY, vài cụm từ ngắn; không rõ thì ghi "".
- Chỉ sửa file trong `{rel}/`, `video-studio/kho/MO-TA.json`, `video-studio/thu-vien-mau/`. Không sửa mã (scripts/, studio/).
- Bạn không chạy được lệnh: chỉ đọc/ghi file. Xong thì trả lời một dòng tiếng Việt: đã làm gì, chỗ nào chưa chắc.
"""
    f = os.path.join(pj, "build", "VIEC-CLAUDE.md")
    os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, "w", encoding="utf8").write(noi_dung)
    return rel + "/build/VIEC-CLAUDE.md"


def goi(pj, viec, cho=900):
    """Gọi Claude Code làm `viec` cho dự án pj. Trả (đạt?, câu trả lời/lỗi)."""
    c = lenh()
    if not c:
        return False, "Máy chưa có lệnh `claude` (Claude Code dòng lệnh). Nhờ Claude trong Anti làm việc ở trên, xong bấm Chạy tiếp."
    f = viet_viec(pj, viec)
    cau = f"Doc file {f} va lam dung viec trong do. Tra loi bang tieng Viet."  # ASCII: qua cmd.exe trên Windows không hỏng
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}  # app mở từ trong Claude Code vẫn gọi được
    t0 = time.time()
    try:
        r = subprocess.run([c, "-p", cau, "--allowedTools", CONG_CU, "--permission-mode", "acceptEdits", "--output-format", "text"],
                           cwd=REPO, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=cho, env=env)
        ok, ra = r.returncode == 0, (r.stdout.strip() or r.stderr.strip())[-3000:]
    except subprocess.TimeoutExpired:
        ok, ra = False, f"Claude chạy quá {cho // 60} phút, đã dừng."
    except OSError as ex:
        ok, ra = False, f"Không chạy được lệnh claude: {ex}"
    with open(os.path.join(pj, "build", "claude.log"), "a", encoding="utf8") as fh:
        fh.write(f"\n===== {time.strftime('%H:%M:%S')} ({time.time() - t0:.0f}s, {'đạt' if ok else 'LỖI'})\nViệc: {viec}\nClaude: {ra}\n")
    return ok, ra


def _tu_kiem():
    import tempfile, json
    d = tempfile.mkdtemp()
    pj = os.path.join(d, "repo", "video-studio", "projects", "zz-a")
    os.makedirs(pj)
    # lệnh claude giả: đọc file việc trong câu lệnh, ghi BAN-DUNG.json cạnh dự án, in một dòng
    gia = os.path.join(d, "claude_gia.py")
    open(gia, "w", encoding="utf8").write(
        "import sys, os, re, json\n"
        "a = sys.argv[1:]; assert a[0] == '-p' and '--allowedTools' in a and 'Bash' not in a[a.index('--allowedTools') + 1]\n"
        "f = re.search(r'Doc file (\\S+)', a[1]).group(1)\n"
        "t = open(f, encoding='utf8').read(); assert 'CHỜ CLAUDE' in t and 'KHÔNG đoán' in t\n"
        "json.dump({'vai': []}, open(os.path.join(os.path.dirname(os.path.dirname(f)), 'BAN-DUNG.json'), 'w'))\n"
        "print('Đã viết BAN-DUNG.json')\n")
    if os.name == "nt":
        bin_ = os.path.join(d, "claude_gia.cmd"); open(bin_, "w").write(f'@"{sys.executable}" "{gia}" %*\n')
    else:
        bin_ = os.path.join(d, "claude_gia"); open(bin_, "w").write(f'#!/bin/sh\nexec "{sys.executable}" "{gia}" "$@"\n'); os.chmod(bin_, 0o755)
    global REPO
    goc, REPO = REPO, os.path.join(d, "repo")
    os.environ["CLAUDE_BIN"] = bin_
    try:
        ok, ra = goi(pj, "CHỜ CLAUDE: đọc build/LOI-NOI.md, viết BAN-DUNG.json")
        assert ok and "BAN-DUNG" in ra and json.load(open(os.path.join(pj, "BAN-DUNG.json"))) == {"vai": []}, (ok, ra)
        assert "đạt" in open(os.path.join(pj, "build", "claude.log"), encoding="utf8").read()
        os.environ["CLAUDE_BIN"] = os.path.join(d, "khong-co")
        ok, ra = goi(pj, "x")
        assert not ok and "Không chạy được" in ra, ra
        del os.environ["CLAUDE_BIN"]
        if not shutil.which("claude"):
            assert goi(pj, "x") == (False, goi(pj, "x")[1]) and "Anti" in goi(pj, "x")[1]
    finally:
        REPO = goc
        os.environ.pop("CLAUDE_BIN", None)
        shutil.rmtree(d, ignore_errors=True)
    print("OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["--tu-kiem"]:
        _tu_kiem()
    elif len(sys.argv) == 3:
        ok, ra = goi(os.path.abspath(sys.argv[1]), sys.argv[2])
        print(ra)
        sys.exit(0 if ok else 1)
    else:
        sys.exit(__doc__)
