#!/usr/bin/env bash
# Seed toàn bộ data demo GSMS lên DB gsms-dev (docker stack trong docker/).
# Idempotent: mọi script trong data_demo/ chạy kiểu get-or-create, chạy lại
# nhiều lần được (không tạo trùng dữ liệu).
#
# Cách dùng:
#   ./run_demo.sh
#
# Trước khi chạy phải có DB gsms-dev đã cài đủ gsms_core + gsms_portal
# (xem README.md phần dev setup). Script tự động: dừng gsms-odoo -> seed
# 3 script -> khởi động lại gsms-odoo.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_DIR="$(cd "$SCRIPT_DIR" && cd ../docker && pwd)"
DB=gsms-dev

# -p docker: khớp đúng project name của stack đang chạy (volume
# docker_gsms_pgdata / docker_gsms_odoo_filestore) dù chạy từ thư mục nào.
COMPOSER() {
    docker compose -p docker -f "$COMPOSE_DIR/docker-compose.yml" "$@"
}

SEED_FILES=(
    "$SCRIPT_DIR/_seed_demo.py"
    "$SCRIPT_DIR/_seed_demo_academic.py"
    "$SCRIPT_DIR/_seed_demo_accounts.py"
)

echo ">>> Stopping gsms-odoo..."
COMPOSER stop gsms-odoo >/dev/null

echo ">>> Ensuring company code (needed for class/MSHS generation)..."
log="$(COMPOSER run --rm -T gsms-odoo odoo shell -d "$DB" --no-http <<'EOF' 2>&1
company = env['res.company'].browse(1)
if not company.code:
    company.sudo().write({'code': 'GX01'})
env.cr.commit()
print('Company ready:', company.name, '| code =', company.code)
EOF
)" || { echo "$log" >&2; exit 1; }
echo "$log" | grep -E "Company ready" || true

for file in "${SEED_FILES[@]}"; do
    echo ">>> Seeding $(basename "$file")..."
    log="$(COMPOSER run --rm -T gsms-odoo odoo shell -d "$DB" --no-http < "$file" 2>&1)" || { echo "$log" >&2; exit 1; }
    echo "$log" | grep -E "===|SKIP" -B1 -A15 || true
done

echo ">>> Restarting gsms-odoo..."
COMPOSER up -d gsms-odoo

echo
echo "=== DEMO DATA READY ==="
echo "Admin:  http://localhost:8021/web        (admin / 8888)"
echo "Portal: http://localhost:8021/gsms       (xem danh sach tai khoan demo: docs/account-demo.md)"
echo "Tat ca tai khoan demo (gồm admin) dung mat khau: 8888"