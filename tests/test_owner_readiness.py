"""Offline readiness alignment; no Azure CLI execution, credentials or live SQL."""
from datetime import datetime,timezone,timedelta
from pathlib import Path
from unittest.mock import Mock,patch
from io import BytesIO
from zipfile import ZipFile
import unittest
from emerald.documents import validate_upload,validate_document,MAX_BYTES
from emerald.errors import Invalid
from infra.build_templates import templates
from scripts.recovery import validate_evidence

class ScanBoundaryTests(unittest.TestCase):
    def test_basic_signatures_do_not_parse_untrusted_contents(self):
        with patch('emerald.documents.ZipFile',side_effect=AssertionError('pre-scan unzip')),patch('subprocess.run',side_effect=AssertionError('pre-scan process')):
            for data,name,resume in [(b'PK\x03\x04not-a-document','a.docx',True),(b'%PDF-broken\n%%EOF','a.pdf',True),(b'\x89PNG\r\n\x1a\nbroken','a.png',False),(b'\xff\xd8\xffbroken','a.jpeg',False)]:
                validate_upload(data,name,resume=resume)
        for data,name,resume in [(b'bad','a.docx',True),(b'bad','a.pdf',True),(b'bad','a.png',False),(b'bad','a.jpg',False),(b'PK\x03\x04','a.docx',False)]:
            with self.assertRaises(Invalid): validate_upload(data,name,resume=resume)

    def test_basic_limits_and_post_scan_deep_checks_both_remain(self):
        with self.assertRaises(Invalid): validate_upload(b'x'*(MAX_BYTES+1),'a.pdf')
        with self.assertRaises(Invalid): validate_upload(b'','a.pdf')
        buffer=BytesIO()
        with ZipFile(buffer,'w') as z:
            z.writestr('[Content_Types].xml','broken')
            z.writestr('word/document.xml','broken')
        validate_upload(buffer.getvalue(),'a.docx')
        with self.assertRaises(Invalid): validate_document(buffer.getvalue(),'a.docx')

    def test_upload_quarantines_without_deep_parsing(self):
        from test_backend import WorkflowTests
        helper=WorkflowTests(); backend=helper.backend()
        backend.require_serving=Mock(); backend.session=Mock(return_value=('sid',{'csrf':'token','expires_at':datetime.now(timezone.utc)+timedelta(hours=1)}))
        helper.blobs.put.return_value={'name':'opaque.docx','etag':'version'}
        with patch('emerald.service.validate_document',side_effect=AssertionError('pre-scan parser')):
            uid=backend.upload('cookie','token',b'PK\x03\x04bounded','resume.docx')
        self.assertIsInstance(uid,str); helper.repo.create_upload.assert_called_once()
        helper.read.extract.assert_not_called()

    # Fake adapters isolate deep-validation behavior; production support stays closed.
    @patch("emerald.service.require_support_schema", return_value=None)
    def test_clean_support_original_must_pass_deep_validation_before_copy(self, _schema):
        from test_storage_authority import StorageAuthorityTests
        helper=StorageAuthorityTests(); backend,item=helper.worker([helper.attachment()])
        backend.blobs.read_clean.return_value=b'not-a-PDF'
        with self.assertRaises(Invalid): backend.transfer(item)
        backend.blobs.release.assert_not_called(); backend.blobs.publish.assert_not_called()
        backend.boards.ensure_case.assert_not_called()

class OwnerPreparationTests(unittest.TestCase):
    def test_budget_template_has_no_implicit_approved_thresholds_or_contingency(self):
        data=templates()['budgets.json']; budget=data['resources'][0]
        self.assertEqual(budget['properties']['amount'],283.31)
        self.assertFalse(data['parameters']['ownerRequestsBudgetCreation']['defaultValue'])
        notices=budget['properties']['notifications']
        for amount in (100,175,225):
            self.assertAlmostEqual(notices['Actual'+str(amount)]['threshold']*283.31/100,amount,delta=.04)
        self.assertAlmostEqual(notices['CalendarForecast']['threshold']*283.31/100,240,delta=.02)
        self.assertEqual(notices['CalendarForecast']['thresholdType'],'Forecasted')

    def test_operations_do_not_require_paid_front_door_or_standby(self):
        operations=templates()['operations.json']
        self.assertEqual({r['type'] for r in operations['resources']},{'Microsoft.Insights/actionGroups','Microsoft.Insights/activityLogAlerts'})
        self.assertNotIn('primaryHost',operations['parameters'])
        self.assertFalse(any(r['type']=='Microsoft.Insights/actionGroups' for r in templates()['global.json']['resources']))
        regional=templates()['regional.json']
        self.assertNotIn('actionGroupId',regional['parameters'])
        web=next(r for r in regional['resources'] if r['type']=='Microsoft.Web/sites' and r['kind']=='app,linux')
        rules=web['properties']['siteConfig']
        self.assertEqual(rules['ipSecurityRestrictionsDefaultAction'],'Deny')
        self.assertIn("empty(parameters('frontDoorId')),json('[]')",rules['ipSecurityRestrictions'])
        self.assertIn('x-azure-fdid',rules['ipSecurityRestrictions'])

    def test_recovery_rejects_expired_credit_contingency_and_unapproved_controls(self):
        now=datetime(2026,10,26,tzinfo=timezone.utc)
        data=dict(operation='recover',approved=True,operator='Abdela',verifiedUtc=now.isoformat(),currency='CAD',totalBudget=283.31,maximumDeployedDays=30,predictedLifecycleCost=170,forecastTeardownCad=240,costControlsAgreed=True,creditExpiryVerified=True,billingCurrencyVerified=True,currentCreditValueVerified=True,forecastIncludesTaxAndCleanup=True,budgetedContinuationApproved=True,lifecycleStartedUtc=now.isoformat(),creditStopUtc='2026-11-22T00:00:00Z',lifecycleCompletionUtc='2026-11-21T00:00:00Z',checks=dict.fromkeys(['identity','sameSigningSecret','storage','scanGate','extraction','sqlPermissions','application','unfinishedWorkReviewed'],True))
        validate_evidence(data,'recover',now=now)
        for changes in [dict(operator='Other operator'),dict(operator=''),dict(totalBudget=383.31),dict(currency='USD'),dict(predictedLifecycleCost=240),dict(predictedLifecycleCost=float('nan')),dict(costControlsAgreed=False),dict(creditExpiryVerified=False),dict(forecastIncludesTaxAndCleanup=False),dict(budgetedContinuationApproved=False),dict(creditStopUtc=now.isoformat()),dict(lifecycleCompletionUtc='2026-11-23T00:00:00Z'),dict(creditStopUtc='2026-11-25T00:00:00Z'),dict(lifecycleStartedUtc=(now-timedelta(days=30)).isoformat())]:
            with self.subTest(changes=changes),self.assertRaises(ValueError): validate_evidence({**data,**changes},'recover',now=now)

    def test_teardown_keeps_cleanup_prerequisites_and_monitoring_until_last(self):
        source=Path('scripts/teardown.ps1').read_text(encoding='utf-8')
        for field in ('supportCleanupVerified','pendingExternalDeletionCount','backupAndSoftDeleteResponsibilitiesRecorded','approvedResourceIds','emerald-sql-protection'):
            self.assertIn(field,source)
        self.assertLess(source.index('supportCleanupVerified'),source.index("Invoke-Azure @('account'"))
        self.assertIn("'rg-emerald-rsjm-canadaeast','rg-emerald-rsjm-eastus','rg-emerald-rsjm-global'",source)
        self.assertIn("$exists -eq 'false'",source)

if __name__=='__main__': unittest.main()
