import re
import uuid
from dataclasses import dataclass, field
from html import escape
from .errors import Invalid
CATEGORIES={'general','upload','results','technical','privacy','feedback','other'}

def validate_support(fields, attachments):
    result={k:str(fields.get(k,'')).strip() for k in ('category','email','subject','message','name','error_reference')}
    if result['category'] not in CATEGORIES: raise Invalid('Choose a category.')
    if (not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',result['email'])
        or len(result['email'].encode('utf-16-le'))//2>254
        or any(ord(c)<32 or ord(c)==127 for c in result['email'])):
        raise Invalid('Enter a valid email address.')
    for key,maximum,required in [('subject',160,True),('message',2000,True),('name',120,False),('error_reference',120,False)]:
        value=result[key]
        # Count UTF-16 code units to agree with browser maxlength and SQL nvarchar length.
        if (required and not value) or len(value.encode('utf-16-le'))//2>maximum or '\x00' in value:
            raise Invalid('Check the '+key.replace('_',' ')+' length.')
    if len(attachments)>1: raise Invalid('Choose at most one attachment.')
    from .documents import validate_upload
    for data,name in attachments: validate_upload(data,name,resume=False)
    return result

SUMMARIES = {
    'general': 'General assistance requested; Helpdesk triage required.',
    'upload': 'Upload assistance requested; Helpdesk triage required.',
    'results': 'Results assistance requested; Helpdesk triage required.',
    'technical': 'Website assistance requested; Helpdesk triage required.',
    'privacy': 'Privacy assistance requested; Helpdesk triage required.',
    'feedback': 'Feedback received; Helpdesk triage required.',
    'other': 'Assistance requested; Helpdesk triage required.',
}

@dataclass(frozen=True)
class PrivateAttachment:
    account: str
    container: str
    name: str

    def __post_init__(self):
        if (not re.fullmatch(r'[a-z0-9]{3,24}', self.account)
            or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{1,61}[a-z0-9])', self.container)
            or not re.fullmatch(r'[0-9a-f-]{36}\.(pdf|png|jpg|jpeg)', self.name)):
            raise Invalid('Invalid private attachment locator')
        if str(uuid.UUID(self.name.rsplit('.',1)[0])) != self.name.rsplit('.',1)[0]:
            raise Invalid('Invalid private attachment locator')

@dataclass(frozen=True)
class CaseDelivery:
    marker: str
    category: str
    email: str = field(repr=False)
    subject: str = field(repr=False)
    message: str = field(repr=False)
    attachment: PrivateAttachment | None = field(default=None,repr=False)

    def __post_init__(self):
        try:
            if str(uuid.UUID(self.marker)) != self.marker: raise ValueError()
        except (ValueError, TypeError, AttributeError):
            raise Invalid('Invalid support reference') from None
        if self.category not in CATEGORIES: raise Invalid('Invalid support category')
        values=validate_support({'category':self.category,'email':self.email,
                                 'subject':self.subject,'message':self.message},[])
        for name in ('email','subject','message'):
            object.__setattr__(self,name,values[name])

    def patch(self, area, field):
        # Staff read only this explicit allowlist in the private project. Escape
        # every submitted value as text; never create markup, URLs or relations
        # from the message. repr deliberately omits personal contact content.
        def text(value):
            return escape(value,quote=True).replace('\r\n','\n').replace('\r','\n').replace('\n','<br>')
        description=('<p>'+SUMMARIES[self.category]+'</p>'
                     '<p><strong>Reply email</strong>: '+text(self.email)+'</p>'
                     '<p><strong>Subject</strong>: '+text(self.subject)+'</p>'
                     '<p><strong>Message</strong>:<br>'+text(self.message)+'</p>')
        if self.attachment is not None:
            if not isinstance(self.attachment,PrivateAttachment): raise Invalid('Invalid attachment')
            import os
            if os.environ.get('EMERALD_STAFF_VIEWER_LINKS_ENABLED')=='true':
                origin=os.environ.get('EMERALD_STAFF_VIEWER_ORIGIN')
                from .deployment_profile import public_origin
                if origin!=public_origin(os.environ.get('EMERALD_STAFF_VIEWER_ORIGIN','')):
                    raise Invalid('Secure viewer origin unavailable')
                link=origin+'/staff/attachments/'+self.marker
                description += '<p><a href="'+text(link)+'">View attachment</a> — authorized Helpdesk sign-in required.</p>'
            else:
                description += ('<p><strong>Private scanned attachment</strong>: Sign in with your authorised Microsoft Entra account in Azure Storage Explorer. '
                                'Open account '+text(self.attachment.account)+', container '+text(self.attachment.container)+', blob '+text(self.attachment.name)+'. '
                                'Access is restricted to Helpdesk staff and independently scanned Clean copies. No access key or shared link is required.</p>')
        return [
            {'op':'add','path':'/fields/System.Title','value':'Contact request'},
            {'op':'add','path':'/fields/System.Description','value':description},
            {'op':'add','path':'/fields/System.AreaPath','value':area},
            {'op':'add','path':'/fields/'+field,'value':self.marker},
        ]
