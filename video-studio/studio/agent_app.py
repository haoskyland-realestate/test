"""Agent trong app (Hào chốt 03/12): bấm nút trong app để chạy scripts/agent.py, duyệt 4 cổng ngay trong app,
bước "CHỜ CLAUDE" thì tự gọi Claude Code trên PC (scripts/goi_claude.py) rồi chạy tiếp. server.py chỉ chuyển yêu cầu sang đây.
Không đổi định dạng timeline: mọi thứ vẫn qua agent.py (trạng thái AGENT.json, nhật ký build/agent.log)."""
import json, os, re, subprocess, sys, threading, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import goi_claude  # noqa: E402

CHAY = {}  # tên dự án → {"chay", "buoc", "ma", "loi", "claude"}
# tham số app gửi → cờ của agent.py (chỉ nhận các cờ này)
CO = {"kich_ban": "--kich-ban", "tai_nguyen": "--tai-nguyen", "du_an": "--du-an", "tham_khao": "--tham-khao", "chon": "--chon",
      "qua": "--qua", "preset": "--preset", "mau": "--mau"}
DUOI = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".html": "text/html; charset=utf-8", ".md": "text/plain; charset=utf-8",
        ".mp4": "video/mp4", ".json": "application/json"}


def doc(p, mac_dinh=None):
    try:
        return json.load(open(p, encoding="utf8"))
    except (OSError, ValueError):
        return mac_dinh


def duoi_file(p, n=2500):
    try:
        return open(p, encoding="utf8", errors="replace").read()[-n:]
    except OSError:
        return ""


def tham_so(body):
    """{"kich_ban": "...", "ca_hai": true, "qua": 3, …} → danh sách cờ agent.py. Giá trị lạ bị bỏ, không chạy lệnh tuỳ ý."""
    a = []
    for k, v in (body or {}).items():
        if k == "ca_hai" and v is True:
            a.append("--ca-hai")
        elif k in CO and isinstance(v, (str, int)) and not isinstance(v, bool) and str(v).strip():
            v = str(v).strip()
            if k == "qua" and v not in ("1", "3", "4"):
                continue
            a += [CO[k], v]
    return a


def dang_chay(name):
    return CHAY.get(name, {}).get("chay", False)


def _vong(name, d, args, tu_claude, viec_dau=None):
    """Chạy agent; gặp "CHỜ CLAUDE" thì gọi Claude rồi chạy lại, tới khi agent chờ Hào, xong, hoặc lỗi.
    Claude làm xong mà agent vẫn chờ đúng việc cũ thì dừng (không lặp vô hạn), báo Hào xem build/claude.log."""
    s = CHAY[name]
    log = open(os.path.join(d, "build", "agent.log"), "a", encoding="utf8")
    try:
        if viec_dau:  # góp ý của Hào: Claude sửa trước, rồi agent chạy lại
            s["buoc"] = "claude"
            ok, s["claude"] = goi_claude.goi(d, viec_dau)
            if not ok:
                s["loi"] = s["claude"]; return
        cu = None
        for _ in range(8):
            s["buoc"] = "agent"
            log.write(f"\n===== {time.strftime('%H:%M:%S')} agent.py {name} {' '.join(args)}\n"); log.flush()
            r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "agent.py"), name, *args], cwd=ROOT,
                               stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONUTF8="1"))
            args, s["ma"] = [], r.returncode
            if r.returncode != 20 or not tu_claude:
                return
            cho = (doc(os.path.join(d, "AGENT.json"), {}) or {}).get("cho", "")
            if cho == cu:
                s["loi"] = "Claude đã làm nhưng agent vẫn chờ đúng việc này (xem nhật ký Claude). Nhờ Claude trong Anti sửa tay, rồi bấm Chạy tiếp."
                return
            cu, s["buoc"] = cho, "claude"
            ok, s["claude"] = goi_claude.goi(d, cho)
            if not ok:
                s["loi"] = s["claude"]; return
    except Exception as ex:  # lỗi bất ngờ: báo lên app, không để trạng thái "đang chạy" mãi
        s["loi"] = f"Lỗi: {ex}"
    finally:
        log.close()
        s["chay"] = False


def chay(name, d, body=None, viec_dau=None):
    """Bắt đầu chạy nền. Trả lỗi (chuỗi) nếu đang chạy."""
    if dang_chay(name):
        return "Agent đang chạy, chờ xong đã"
    os.makedirs(os.path.join(d, "build"), exist_ok=True)
    tu = bool(goi_claude.lenh()) and not (body or {}).get("khong_claude")
    CHAY[name] = {"chay": True, "buoc": "agent", "ma": None, "loi": "", "claude": "", "luc": time.time()}
    threading.Thread(target=_vong, args=(name, d, tham_so(body), tu, viec_dau), daemon=True).start()
    return ""


def trang_thai(name, d):
    st = doc(os.path.join(d, "AGENT.json"))
    out = os.path.join(ROOT, "out")
    yt = name.replace("_tiktok_", "_youtube_") if "_tiktok_" in name else name + "-youtube"
    ab = os.path.join(ROOT, "anh-bia", name)
    md = {k: duoi_file(os.path.join(d, f), 20000) for k, f in (("xep", "XEP-CANH.md"), ("storyboard", "STORYBOARD.md"), ("tram", "TRAM-CANH.md"),
                                                                 ("mau", "MAU-SAC.md"), ("can_hoi", "CAN-HOI.md"), ("anh_bia", os.path.join("..", "..", "anh-bia", name, "ANH-BIA.md")))
          if os.path.exists(os.path.join(d, f))}
    return {"st": st, **{k: v for k, v in CHAY.get(name, {"chay": False}).items() if k != "luc"},
            "claude_co": bool(goi_claude.lenh()), "log": duoi_file(os.path.join(d, "build", "agent.log")),
            "claude_log": duoi_file(os.path.join(d, "build", "claude.log"), 1500), "can_hoi": doc(os.path.join(d, "build", "CAN-HOI.json")), "md": md,
            "co": {"chon": os.path.exists(os.path.join(d, "build", "chon-hieu-ung.html")), "storyboard": os.path.exists(os.path.join(d, "build", "storyboard.jpg")),
                   "mau": os.path.exists(os.path.join(d, "mau", "truoc-sau.jpg")), "xem": os.path.exists(os.path.join(out, name + ".xem.mp4")),
                   "cuoi": os.path.exists(os.path.join(out, name + ".mp4")), "yt": yt if os.path.exists(os.path.join(out, yt + ".mp4")) else "",
                   "anh_bia": sorted(f for f in os.listdir(ab) if f.endswith(".png")) if os.path.isdir(ab) else []}}


def tra_loi_cong1(name, d, body):
    """Hào trả lời cổng 1 trong app: {"sua": {"từ sai": "từ đúng"}, "dung": ["Rambach", "271"], "cat": [[a, b], …]}.
    Ghi meta.sua_tu, meta.da_duyet (giữ .bak); cắt từng đoạn bằng cat_doan.py (từ cuối lên đầu để mốc phía trước không dời); rồi qua cổng 1."""
    T = os.path.join(d, "timeline.json")
    tl = doc(T)
    sua = {str(k).strip(): str(v).strip() for k, v in (body.get("sua") or {}).items() if str(k).strip() and str(v).strip()}
    dung = [str(x).strip() for x in body.get("dung") or [] if str(x).strip()]
    cat = sorted(([float(a), float(b)] for a, b in body.get("cat") or [] if 0 <= float(a) < float(b)), reverse=True)
    m = tl.setdefault("meta", {})
    if sua:
        m["sua_tu"] = {**m.get("sua_tu", {}), **sua}
    if dung:
        m["da_duyet"] = list(dict.fromkeys(m.get("da_duyet", []) + dung))
    import shutil
    shutil.copy(T, T + ".bak")
    json.dump(tl, open(T, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    for a, b in cat:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "cat_doan.py"), d, str(a), str(b)], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf8", errors="replace", env=dict(os.environ, PYTHONUTF8="1"))
        if r.returncode:
            return f"Cắt {a}–{b}s lỗi: {(r.stdout + r.stderr)[-400:]}"
    return chay(name, d, {"qua": 1})


def gop_y(name, d, body):
    """Hào góp ý ở cổng 3 (storyboard) hoặc 4 (bản xem): Claude sửa BAN-DUNG.json/timeline, agent lập lại storyboard (Hào chốt lại)."""
    y, cong = str(body.get("gop_y") or "").strip()[:3000], body.get("cong")
    if not y or cong not in (3, 4):
        return "Cần ghi điều muốn sửa"
    SP = os.path.join(d, "AGENT.json")
    st = doc(SP, {"qua": []})
    st["qua"] = [q for q in st.get("qua", []) if q not in (3, 4)]  # sửa xong phải duyệt lại storyboard + bản xem
    json.dump(st, open(SP, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    viec = (f"Hào góp ý ở cổng {cong} ({'storyboard' if cong == 3 else 'bản xem 540×960'}): «{y}». Sửa đúng ý đó trong BAN-DUNG.json (chữ, vai, cảnh) "
            f"hoặc timeline.json (meta.sua_tu, meta.cau_hinh, cảnh trám broll có \"tram\") của dự án. Ý không rõ hoặc cần số liệu mới chưa có nguồn thì KHÔNG đoán: "
            f"ghi câu hỏi vào GOP-Y-CAN-HOI.md của dự án.")
    return chay(name, d, None, viec)


def chon_anh_bia(name, kieu):
    if not re.fullmatch(r"(tiktok|youtube)-[ABC]", str(kieu)):
        return "Phương án không hợp lệ"
    f = os.path.join(ROOT, "anh-bia", name, "ANH-BIA.md")
    if not os.path.exists(f):
        return "Chưa có ảnh bìa"
    open(f, "a", encoding="utf8").write(f"- Hào chọn: {kieu} ({time.strftime('%Y-%m-%d %H:%M')})\n")
    return ""


def tep(name, d, rel):
    """Đường dẫn thật của file app được xem (ảnh storyboard, trang chọn hiệu ứng, ảnh bìa, màu trước/sau); None nếu ngoài phạm vi."""
    rel = str(rel or "").replace("\\", "/")
    goc = os.path.join(ROOT, "anh-bia", name) if rel.startswith("anh-bia/") else d
    if rel.startswith("anh-bia/"):
        rel = rel[len("anh-bia/"):]
    p = os.path.realpath(os.path.join(goc, rel))
    if os.path.splitext(p)[1].lower() not in DUOI or os.path.commonpath([p, os.path.realpath(goc)]) != os.path.realpath(goc) or not os.path.isfile(p):
        return None
    return p


def _tu_kiem():
    import tempfile, shutil
    assert tham_so({"kich_ban": "https://docs.google.com/x", "ca_hai": True, "qua": 3, "lenh": "rm -rf /", "mau": ""}) == \
        ["--kich-ban", "https://docs.google.com/x", "--ca-hai", "--qua", "3"], "chỉ nhận cờ đã biết"
    assert tham_so({"qua": 2}) == [] and tham_so({"ca_hai": "yes"}) == []
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "build"))
    open(os.path.join(d, "STORYBOARD.md"), "w").write("x")
    assert tep("a", d, "STORYBOARD.md") and tep("a", d, "../../etc/passwd") is None and tep("a", d, "timeline.py") is None
    assert tep("a", d, "/etc/hostname") is None
    json.dump({"version": 1, "meta": {"sua_tu": {"a": "b"}}, "clips": [], "transitions": []}, open(os.path.join(d, "timeline.json"), "w"))
    CHAY["zz"] = {"chay": True}  # không cho chạy chồng
    assert chay("zz", d) == "Agent đang chạy, chờ xong đã"
    assert "đang chạy" in tra_loi_cong1("zz", d, {"sua": {"Rambach": "Grand Park"}, "dung": ["271"]})
    m = doc(os.path.join(d, "timeline.json"))["meta"]
    assert m["sua_tu"] == {"a": "b", "Rambach": "Grand Park"} and m["da_duyet"] == ["271"], m
    assert gop_y("zz", d, {"gop_y": "", "cong": 3}) and chon_anh_bia("zz", "tiktok-D")
    shutil.rmtree(d)
    print("OK")


if __name__ == "__main__" and sys.argv[1:] == ["--tu-kiem"]:
    _tu_kiem()
