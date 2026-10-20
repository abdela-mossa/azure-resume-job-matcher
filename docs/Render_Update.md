# Temporary Render demo update

This milestone authorises updating only the existing Free service after the reviewed
commit is pushed to `origin/main`. No service creation, paid resource or Auto-Deploy
change is authorised. The repository keeps `plan: free` and `autoDeployTrigger: "off"`.
Live service/billing settings were not accessible in this session and are unverified.

## Manual update

1. Open the Render dashboard and select the existing Emerald demo web service
   associated with `abdelaCU/azure-resume-job-matcher`, branch `main`. Do not create
   a replacement service. Confirm it is Free and Auto-Deploy is Off; retain those
   settings. Stop if the update requires an upgrade or payment.
2. Use Manual Deploy to deploy the reviewed milestone commit from `main`. If a
   specific-commit option is available, choose the full commit ID reported with
   this milestone. Otherwise verify that latest `main` is that commit before deploying.
3. Wait for Live and verify Render's deployed revision matches that commit. Retain
   existing build/start commands and Free configuration. Do not enable Auto-Deploy.
4. Open the service HTTPS URL. Check Home, How it works, About Us, Contact Us,
   Privacy and FAQ, logo/styles and desktop/mobile navigation. No Admin link should
   appear; `/admin/sign-in` should return 404. Contact must remain disabled.
5. Use synthetic PDF/DOCX fixtures only. Verify validation/discard success, unsupported
   format rejection and the 5 MB boundary. No extraction, results, metrics or sending
   should be presented as working. Do not upload personal resumes.
6. Record the service URL, deployed commit, Free/Auto-Deploy settings, time and
   observed checks. Local test results alone do not establish a successful deployment.

Render remains temporary. Azure startup/Gunicorn review and all Azure deployment,
processing, support integration and recovery work remain separate future milestones.
