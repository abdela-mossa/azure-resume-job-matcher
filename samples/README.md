# Synthetic verification samples

The PDF, DOCX and text résumés, JSON jobs and workbook contain synthetic examples for automated checks and controlled Azure acceptance. Example application URLs are illustrations, not vacancies. No real résumé or private catalogue is required.

Run [automated verification](../docs/testing.md) to check them. `python tools/generate_samples.py` regenerates the fixtures. The workbook uses the SSMS reader's headers; its example import window is December 1–4, 2026. Review the source and dates before any import; never change real posting dates just to activate jobs.

For deployment, follow the [Azure setup guide](../docs/azure-setup.md). These samples do not provide a standalone application or offline deployment.
