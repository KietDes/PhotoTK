"""Sao lưu BỘ NÃO dự án (2 nơi: Drive + ổ C).

Chạy:  python BO_NAO/sao_luu_bo_nao.py

1. Xuất lịch sử chat Claude (file .jsonl trong ~/.claude/projects/<dự án>/) ra Markdown dễ đọc
   -> BO_NAO/LICH_SU_CHAT/  (chỉ lời bạn + lời Claude, bỏ log công cụ)
2. Chép cả thư mục BO_NAO + chat gốc (.jsonl) + bộ nhớ Claude -> C:/BO_NAO_BACKUP/<tên dự án>/
"""
import json, re, shutil, sys
from datetime import datetime
from pathlib import Path

DU_AN = Path(__file__).resolve().parent.parent              # thư mục dự án trên Drive (BO_NAO/..)
BO_NAO = DU_AN / "BO_NAO"
CHAT_MD = BO_NAO / "LICH_SU_CHAT"
BACKUP_C = Path("C:/BO_NAO_BACKUP") / DU_AN.name


def thu_muc_chat_claude():
    """~/.claude/projects/<đường dẫn dự án đã mã hoá>: ký tự không phải chữ/số -> '-'."""
    ten = re.sub(r"[^A-Za-z0-9]", "-", str(DU_AN))
    p = Path.home() / ".claude" / "projects" / ten
    return p if p.exists() else None


def lam_sach(text):
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
    text = re.sub(r"</?pasted_content[^>]*>", "", text)
    return text.strip()


def xuat_1_phien(jsonl: Path):
    tieu_de, dong = jsonl.stem, []
    ngay_dau = None
    for line in jsonl.open(encoding="utf-8", errors="replace"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("type") == "custom-title" and d.get("customTitle"):
            tieu_de = d["customTitle"]
        if d.get("type") not in ("user", "assistant") or d.get("isSidechain") or d.get("isMeta"):
            continue
        content = (d.get("message") or {}).get("content")
        if isinstance(content, str):
            parts = [content]
        else:
            parts = [b.get("text", "") for b in content or [] if b.get("type") == "text"]
        text = lam_sach("\n".join(parts))
        if not text or text.startswith(("<command-", "<local-command", "[Request interrupted")):
            continue
        ts = d.get("timestamp", "")[:16].replace("T", " ")
        ngay_dau = ngay_dau or ts[:10]
        if d.get("isCompactSummary"):
            text = "_(Tóm tắt tự động khi hết ngữ cảnh — rút gọn)_\n\n" + text[:1500] + " …"
        ai = "🧑 BẠN" if d["type"] == "user" else "🤖 CLAUDE"
        dong.append(f"### {ai} — {ts} (UTC)\n\n{text}\n")
    if not dong:
        return None
    ten_file = re.sub(r'[\\/:*?"<>|]', "-", f"{ngay_dau}_{tieu_de}")[:120] + ".md"
    for cu in CHAT_MD.glob(f"*.md"):
        if jsonl.stem in cu.read_text(encoding="utf-8", errors="ignore")[:400] and cu.name != ten_file:
            cu.unlink()
    out = CHAT_MD / ten_file
    out.write_text(f"# {tieu_de}\n\nPhiên `{jsonl.stem}` · xuất {datetime.now():%d/%m/%Y %H:%M}\n\n"
                   + "\n".join(dong), encoding="utf-8")
    return out


def main():
    try:  # tên thư mục có dấu: console cp1252 không in được -> ép UTF-8
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    CHAT_MD.mkdir(parents=True, exist_ok=True)
    src = thu_muc_chat_claude()
    if src:
        for f in sorted(src.glob("*.jsonl")):
            out = xuat_1_phien(f)
            if out:
                print("chat ->", out.name)
    else:
        print("Không thấy lịch sử chat Claude trên máy này (bỏ qua bước 1).")

    # Bản sao ổ C
    if BACKUP_C.exists():
        shutil.rmtree(BACKUP_C / "BO_NAO", ignore_errors=True)
    shutil.copytree(BO_NAO, BACKUP_C / "BO_NAO")
    if src:
        raw = BACKUP_C / "chat_goc_jsonl"
        raw.mkdir(parents=True, exist_ok=True)
        for f in src.glob("*.jsonl"):
            shutil.copy2(f, raw / f.name)
        if (src / "memory").exists():
            shutil.rmtree(BACKUP_C / "bo_nho_claude", ignore_errors=True)
            shutil.copytree(src / "memory", BACKUP_C / "bo_nho_claude")
    print("Đã sao lưu ->", BACKUP_C)


if __name__ == "__main__":
    sys.exit(main())
