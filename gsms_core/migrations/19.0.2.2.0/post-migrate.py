# -*- coding: utf-8 -*-

"""Backfill mã khối (code) cho 5 khối mẫu dùng chung.

Từ 19.0.2.2.0 gsms.level có field `code` (Mã khối) — mã do admin tự đặt,
dùng làm thành phần Mã khối trong mã lớp (ms_lop). File dữ liệu
data/gsms_level_data.xml là noupdate nên không gán lại record đã tồn tại;
chạy ở đây để cấp mã mặc định cho 5 khối mẫu chỉ khi code còn NULL
(không ghi đè mã admin đã tự đặt).
"""

SEED_LEVEL_CODES = {
    'Khai Tâm': 'KT',
    'Rước Lễ': 'RL',
    'Bao Đồng': 'BD',
    'Thêm Sức': 'TS',
    'Vào Đời': 'VD',
}


def migrate(cr, version):
    for name, code in SEED_LEVEL_CODES.items():
        cr.execute(
            'UPDATE gsms_level SET code = %s WHERE code IS NULL AND name = %s',
            (code, name),
        )
