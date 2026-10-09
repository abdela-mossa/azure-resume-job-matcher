from io import BytesIO
import unittest
from zipfile import ZipFile
from werkzeug.test import EnvironBuilder

from app import app, MAX_FILE_BYTES


def docx_bytes(padding=None):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>')
        if padding is not None:
            archive.writestr("padding.bin", b"\r" * padding)
    return buffer.getvalue()


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def upload(self, data, filename):
        builder = EnvironBuilder(path="/", method="POST", data={"resume": (BytesIO(data), filename)})
        environment = builder.get_environ()
        try:
            return self.client.open(environment)
        finally:
            environment["wsgi.input"].close()
            builder.close()

    def test_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Find Matching Jobs", response.data)

    def test_valid_pdf_and_docx(self):
        for data, filename in ((b"%PDF-1.4\nexample\n%%EOF", "resume.PDF"), (docx_bytes(), "resume.docx")):
            with self.subTest(filename=filename):
                response = self.upload(data, filename)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"File validation passed. Resume extraction and job matching are not implemented yet. Your uploaded file has been discarded.", response.data)
                self.assertIn(b"discarded", response.data)

    def test_rejections(self):
        cases = [(b"", "resume.pdf", b"empty"), (b"hello", "resume.txt", b"Only PDF"),
                 (b"hello", "resume.pdf", b"valid PDF"), (b"%PDF-1.4", "resume.pdf", b"valid PDF"),
                 (b"hello", "resume.docx", b"damaged"), (b"hello", "", b"Choose")]
        for data, filename, message in cases:
            with self.subTest(filename=filename, data=data):
                response = self.upload(data, filename)
                self.assertEqual(response.status_code, 400)
                self.assertIn(message, response.data)

    def test_missing(self):
        self.assertEqual(self.client.post("/").status_code, 400)

    def test_images_receive_format_message(self):
        for filename, signature in (("synthetic.png", b"\x89PNG\r\n\x1a\n"),
                                    ("synthetic.jpg", b"\xff\xd8\xff")):
            for size in (100, 165536):
                with self.subTest(filename=filename, size=size):
                    response = self.upload(signature + b"\r" * (size - len(signature)), filename)
                    self.assertEqual(response.status_code, 400)
                    self.assertIn(b"Only PDF and DOCX files are supported.", response.data)
                    self.assertNotIn(b"too large", response.data)

    def test_size_boundary(self):
        data = b"%PDF-1.4\n" + b" " * (MAX_FILE_BYTES - 15) + b"\n%%EOF"
        self.assertEqual(len(data), MAX_FILE_BYTES)
        self.assertEqual(self.upload(data, "resume.pdf").status_code, 200)
        self.assertEqual(self.upload(data + b" ", "resume.pdf").status_code, 413)
        self.assertEqual(self.upload(data + b" " * 100000, "resume.pdf").status_code, 413)

    def test_docx_archive_limits_and_xml(self):
        for parts in (
            {"other.txt": "not a document"},
            {"[Content_Types].xml": "broken", "word/document.xml": "broken"},
            {"[Content_Types].xml": "x" * (20 * 1024 * 1024 + 1), "word/document.xml": "x"},
        ):
            buffer = BytesIO()
            with ZipFile(buffer, "w", compression=8) as archive:
                for name, value in parts.items():
                    archive.writestr(name, value)
            self.assertEqual(self.upload(buffer.getvalue(), "resume.docx").status_code, 400)

    def test_multipart_buffer_headroom_and_production_stream(self):
        # CR bytes crossing 64 KiB parser reads used to trigger a false 413.
        # A fixed boundary makes this deterministic, unlike test-client encoding.
        for extension in ("pdf", "docx"):
            for size in (1000, 165536, MAX_FILE_BYTES - 1, MAX_FILE_BYTES, MAX_FILE_BYTES + 1):
                if extension == "pdf":
                    data = b"%PDF-1.4\n" + b"\r" * (size - 15) + b"\n%%EOF"
                else:
                    data = docx_bytes(size - len(docx_bytes(0)))
                self.assertEqual(len(data), size)
                for terminated in (False, True):
                    with self.subTest(extension=extension, size=size, gunicorn_stream=terminated):
                        prefix = (f'--fixed\r\nContent-Disposition: form-data; name="resume"; filename="synthetic.{extension}"\r\n'
                                  'Content-Type: application/octet-stream\r\n\r\n').encode()
                        body = prefix + data + b"\r\n--fixed--\r\n"
                        builder = EnvironBuilder(path="/", method="POST", input_stream=BytesIO(body),
                            content_type="multipart/form-data; boundary=fixed", content_length=len(body))
                        environment = builder.get_environ()
                        if terminated:
                            environment["wsgi.input_terminated"] = True
                        try:
                            response = self.client.open(environment)
                            self.assertEqual(response.status_code, 200 if size <= MAX_FILE_BYTES else 413)
                            self.assertIn(b"File validation passed" if size <= MAX_FILE_BYTES else b"The file is too large", response.data)
                        finally:
                            environment["wsgi.input"].close()
                            builder.close()

    def test_request_safety_limits_remain_enforced(self):
        response = self.upload(b"x" * (MAX_FILE_BYTES + 64 * 1024), "synthetic.pdf")
        self.assertEqual(response.status_code, 413)
        self.assertIn(b"request exceeds a safety limit", response.data)
        response = self.client.post("/", data={"extra": "x" * (128 * 1024 + 1)}, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 413)
        response = self.client.post("/", data={str(i): "x" for i in range(11)}, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 413)


if __name__ == "__main__":
    unittest.main()
