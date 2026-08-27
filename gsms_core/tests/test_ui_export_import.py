import io
import json

from openpyxl import Workbook, load_workbook

from odoo import http as odoo_http
from odoo.tests import HttpCase

from .common import GsmsTestMixin

XLSX_MIMETYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def _login_as_tester(test):
    """Tạo user có quyền đọc/ghi gsms.student + base_import, đăng nhập qua HTTP.

    Dùng group_school_admin (không phải group_teacher): từ Giai đoạn 1',
    teacher chỉ có quyền đọc gsms.student (xem docs/giai-doan-1-core-admin.md
    mục 3) — import/export dữ liệu học sinh là việc của quản trị trường.
    """
    login = 'import_tester'
    user = test.env['res.users'].search([('login', '=', login)])
    if not user:
        user = test.env['res.users'].create({
            'name': login,
            'login': login,
            'password': 'secret123',
            'group_ids': [(6, 0, [
                test.env.ref('base.group_user').id,
                test.env.ref('base.group_allow_export').id,
                test.env.ref('gsms_core.group_school_admin').id,
            ])],
        })
    test.authenticate(login, 'secret123')
    return user


def _csrf(test):
    return odoo_http.Request.csrf_token(test)


class TestListFormExport(HttpCase, GsmsTestMixin):
    """0.3: UI list/form + export Excel tự sinh, không cần code thêm."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._gsms_setup_company()

    def test_views_available_for_webclient(self):
        views = self.env['gsms.student'].get_views([(False, 'list'), (False, 'form')])
        self.assertIn('list', views['views'])
        self.assertIn('form', views['views'])

    def test_export_xlsx_via_web_endpoint(self):
        _login_as_tester(self)
        company = self.env.ref('base.main_company')
        students = self.env['gsms.student'].create([
            {'name': 'Nguyen Van A', 'company_id': company.id},
            {'name': 'Tran Thi B', 'company_id': company.id},
        ])
        params = {
            'model': 'gsms.student',
            'fields': [
                {'name': 'name', 'label': 'Student Name', 'type': 'char'},
                {'name': 'company_id/id', 'label': 'School', 'type': 'many2one'},
            ],
            'ids': [],
            # Scope tới đúng 2 record vừa tạo — không dùng domain=[] vì DB
            # dev có thể có sẵn dữ liệu thật khác (không phải test data).
            'domain': [('id', 'in', students.ids)],
            'import_compat': False,
            'context': {},
        }
        resp = self.url_open('/web/export/xlsx', data={
            'data': json.dumps(params),
            'csrf_token': _csrf(self),
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn('application/vnd.openxmlformats', resp.headers.get('Content-Type', ''))
        wb = load_workbook(io.BytesIO(resp.content))
        rows = list(wb.active.iter_rows(values_only=True))
        self.assertEqual(rows[0], ('Student Name', 'School'))
        self.assertEqual(sorted(r[0] for r in rows[1:]), ['Nguyen Van A', 'Tran Thi B'])


class TestBaseImportWizard(HttpCase, GsmsTestMixin):
    """0.4: wizard import Excel chuẩn (base_import) báo lỗi đúng dòng/cột."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._gsms_setup_company()

    def _call_kw(self, model, method, args):
        rpc = {
            'jsonrpc': '2.0',
            'method': 'call',
            'params': {'model': model, 'method': method, 'args': args, 'kwargs': {}},
        }
        resp = self.url_open('/web/dataset/call_kw', json=rpc)
        self.assertEqual(resp.status_code, 200)
        return resp.json()['result']

    def _make_import_record(self):
        return self.env['base_import.import'].create({'res_model': 'gsms.student'})

    def _upload_xlsx(self, import_id, content):
        resp = self.url_open(
            '/base_import/set_file?id=%s' % import_id,
            data={'csrf_token': _csrf(self)},
            files={'ufile': ('students.xlsx', content, XLSX_MIMETYPE)},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'true', resp.content)

    @staticmethod
    def _make_xlsx(rows):
        wb = Workbook()
        ws = wb.active
        for row in rows:
            ws.append(row)
        out = io.BytesIO()
        wb.save(out)
        return out.getvalue()

    def test_import_reports_correct_row_and_field(self):
        _login_as_tester(self)
        company = self.env.ref('base.main_company')
        count_before = self.env['gsms.student'].search_count([])
        content = self._make_xlsx([
            ['name', 'company_id/id'],
            ['Nguyen Van A', company.id],   # file row 2 — hợp lệ
            ['', company.id],               # file row 3 — thiếu name bắt buộc
            ['Tran Thi B', company.id],     # file row 4 — hợp lệ
        ])
        imp = self._make_import_record()
        self._upload_xlsx(imp.id, content)

        preview = self._call_kw('base_import.import', 'parse_preview',
                                [imp.id, {'encoding': 'utf-8', 'has_headers': True}])
        self.assertEqual(preview['headers'], ['name', 'company_id/id'])

        fields = ['name', 'company_id/id']
        columns = ['name', 'company_id/id']
        options = {'encoding': 'utf-8', 'separator': ',', 'has_headers': True}
        result = self._call_kw('base_import.import', 'execute_import',
                               [imp.id, fields, columns, options, False])

        # Hành vi thật phát hiện: có 1 dòng lỗi => toàn bộ batch bị rollback
        # (load() trả ids=False), không tạo thêm record nào (so với trước
        # khi import — không giả định bảng đang trống, DB dev có thể có
        # sẵn dữ liệu thật khác).
        self.assertFalse(result['ids'])
        self.assertEqual(self.env['gsms.student'].search_count([]), count_before)

        errors = [m for m in result['messages'] if m.get('type') == 'error']
        self.assertTrue(errors)
        # Hành vi thật: message đầu là lỗi cấp batch (trỏ dòng đầu của batch),
        # sau đó mới đến các lỗi per-row với rows chính xác từng dòng.
        name_errors = [e for e in errors if e.get('field') == 'name']
        self.assertTrue(name_errors)
        self.assertIn('Missing required value', name_errors[0]['message'])
        # Dòng bị lỗi = dòng file 3 (header dòng 1, dữ liệu bắt đầu dòng 2):
        # chỉ số báo về là 1 (0-based trong ma trận dữ liệu sau header).
        self.assertEqual(name_errors[0]['rows'], {'from': 1, 'to': 1})

    def test_import_preview_matches_columns(self):
        _login_as_tester(self)
        company = self.env.ref('base.main_company')
        content = self._make_xlsx([
            ['Student Name', 'School'],
            ['Nguyen Van A', company.id],
        ])
        imp = self._make_import_record()
        self._upload_xlsx(imp.id, content)

        preview = self._call_kw('base_import.import', 'parse_preview',
                                [imp.id, {'encoding': 'utf-8', 'has_headers': True}])
        self.assertEqual(preview['headers'], ['Student Name', 'School'])
        # wizard tự gợi ý mapping cột theo header (key JSON dict là string)
        self.assertEqual(preview['matches'], {'0': ['name'], '1': ['company_id']})
