"""Tổng hợp báo cáo công tác tư pháp – điểm vào dòng lệnh.

  run.py cau-hinh   <thu_muc_du_an>                         tạo cau-hinh.xlsx mẫu (nếu chưa có)
  run.py trich-xuat <thu_muc_bao_cao_don_vi> [--du-an D] [--ra LAM_VIEC] [--tham-khao FILE ...]
  run.py kiem-tra   <lam_viec> [--doi-chieu FILE ...]        kiểm tra tự động + kiểm tra tong-hop.json
  run.py xuat       <lam_viec> [--cho-phep-loi]              xuất Word + 3 file Excel
  run.py tu-kiem-tra                                         chạy thử toàn bộ trên dữ liệu giả lập
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from common import LoiSkill, read_json, thu_muc_trung_gian  # noqa: E402


def lam_viec_mac_dinh(du_an: Path) -> Path:
    import cau_hinh
    nam = cau_hinh.doc(du_an)["chung"].get("nam_bao_cao") or ""
    return du_an / f"ket-qua-{nam}"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run.py")
    sub = ap.add_subparsers(dest="lenh", required=True)

    a = sub.add_parser("cau-hinh")
    a.add_argument("du_an")

    a = sub.add_parser("trich-xuat")
    a.add_argument("dau_vao")
    a.add_argument("--du-an")
    a.add_argument("--ra")
    a.add_argument("--tham-khao", nargs="*", default=[])

    a = sub.add_parser("kiem-tra")
    a.add_argument("lam_viec")
    a.add_argument("--doi-chieu", nargs="*", default=[])

    a = sub.add_parser("xuat")
    a.add_argument("lam_viec")
    a.add_argument("--cho-phep-loi", action="store_true")

    sub.add_parser("tu-kiem-tra")

    args = ap.parse_args(argv)
    try:
        if args.lenh == "cau-hinh":
            import cau_hinh
            p = cau_hinh.tao_mau(Path(args.du_an))
            print(f"File cấu hình: {p}")
        elif args.lenh == "trich-xuat":
            import trich_xuat
            dau_vao = Path(args.dau_vao).resolve()
            du_an = Path(args.du_an).resolve() if args.du_an else dau_vao.parent
            lam_viec = Path(args.ra).resolve() if args.ra else lam_viec_mac_dinh(du_an)
            kq = trich_xuat.kiem_ke(dau_vao, lam_viec, du_an)
            if args.tham_khao:
                trich_xuat.trich_tham_khao([Path(x) for x in args.tham_khao], lam_viec)
            trich_xuat.in_tom_tat(kq)
            print(f"\nThư mục làm việc: {lam_viec}")
            print(f"Văn bản đã trích: {thu_muc_trung_gian(lam_viec) / 'van-ban'}")
        elif args.lenh == "kiem-tra":
            import kiem_tra
            kiem_tra.chay(Path(args.lam_viec).resolve(), [Path(x) for x in args.doi_chieu])
        elif args.lenh == "xuat":
            import kiem_tra
            import xuat_excel
            import xuat_word
            lv = Path(args.lam_viec).resolve()
            loi = kiem_tra.chay(lv, None)
            if loi and not args.cho_phep_loi:
                raise LoiSkill(f"BỊ CHẶN: {loi} lỗi dữ liệu nghiêm trọng (xem phía trên). Sửa tong-hop.json rồi chạy lại.")
            paths = [xuat_word.xuat(lv)] + xuat_excel.xuat(lv)
            print("\nĐÃ XUẤT:")
            for p in paths:
                print(f"  {p}")
        elif args.lenh == "tu-kiem-tra":
            import tu_kiem_tra
            return tu_kiem_tra.chay()
    except LoiSkill as e:
        print(f"\n{e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
