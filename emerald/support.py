import re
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
