"""Local resume upload validation. No extraction, storage, or matching."""

from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile
import xml.etree.ElementTree as ET

from flask import Flask, render_template, request
from werkzeug.exceptions import RequestEntityTooLarge

app = Flask(__name__)
MAX_FILE_BYTES = 5 * 1024 * 1024
# Leave room for multipart form headers while separately enforcing the file limit.
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES + 64 * 1024
# Werkzeug reads multipart data in 64 KiB chunks and can retain boundary bytes
# between reads. Give that buffer headroom; this does not change the file limit.
app.config["MAX_FORM_MEMORY_SIZE"] = 128 * 1024
app.config["MAX_FORM_PARTS"] = 10


def validate_format(data, extension):
    if extension == ".pdf":
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            return "This file does not look like a valid PDF. Export it as PDF and try again."
        return None

    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if len(entries) > 1000 or len(names) != len(set(names)):
                return "This DOCX has an unsupported archive structure."
            if any(entry.flag_bits & 1 for entry in entries):
                return "Encrypted DOCX files are not supported."
            if sum(entry.file_size for entry in entries) > 20 * 1024 * 1024:
                return "This DOCX expands beyond the safe validation limit."
            required = ("[Content_Types].xml", "word/document.xml")
            if any(name not in names for name in required):
                return "This file does not look like a valid DOCX. Save it as DOCX and try again."
            for name, expected in (
                (required[0], "{http://schemas.openxmlformats.org/package/2006/content-types}Types"),
                (required[1], "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}document"),
            ):
                xml = archive.read(name)
                if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
                    return "This DOCX contains unsupported XML declarations."
                root = ET.fromstring(xml)
                if root.tag != expected:
                    return "This DOCX contains an invalid document structure."
                if name == required[0] and not any(
                    item.attrib.get("PartName") == "/word/document.xml"
                    and item.attrib.get("ContentType")
                    == "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
                    for item in root
                ):
                    return "This file is not a standard DOCX document."
    except (BadZipFile, KeyError, ET.ParseError, RuntimeError, NotImplementedError, ValueError, OSError):
        return "This DOCX is damaged or unsupported. Save a new copy and try again."
    return None


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")
    upload = request.files.get("resume")
    if upload is None:
        return render_template("index.html", error="Choose a PDF or DOCX resume first."), 400
    try:
        if not upload.filename or not upload.filename.strip():
            return render_template("index.html", error="Choose a PDF or DOCX resume first."), 400
        extension = Path(upload.filename).suffix.lower()
        if extension not in {".pdf", ".docx"}:
            return render_template("index.html", error="Only PDF and DOCX files are supported."), 400
        data = upload.stream.read(MAX_FILE_BYTES + 1)
        if not data:
            return render_template("index.html", error="The selected file is empty. Choose a resume with content."), 400
        if len(data) > MAX_FILE_BYTES:
            return render_template("index.html", error="The file is too large. Choose a file of 5 MB or less."), 413
        error = validate_format(data, extension)
        del data
        if error:
            return render_template("index.html", error=error), 400
        return render_template(
            "index.html",
            success="File validation passed. Resume extraction and job matching are not implemented yet. Your uploaded file has been discarded.",
        )
    finally:
        upload.close()


@app.get("/how-it-works")
def how_it_works():
    return render_template("how.html", title="How it works")


@app.get("/about")
def about():
    return render_template("about.html", title="About Us")


@app.get("/contact")
def contact():
    return render_template("contact.html", title="Contact Us")


@app.get("/faq")
def faq():
    return render_template("faq.html", title="FAQ")


@app.get("/privacy")
def privacy():
    return render_template("privacy.html", title="Privacy")


@app.get("/admin/sign-in")
def admin_signin():
    return render_template("signin.html", title="Admin sign-in")


@app.errorhandler(RequestEntityTooLarge)
def too_large(_error):
    return render_template("index.html", error="The upload request exceeds a safety limit. Choose one PDF or DOCX of 5 MB or less, without extra form fields."), 413


@app.after_request
def response_headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
