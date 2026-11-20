"""Optional advertised salary metadata; never a matching/scoring input."""
from collections.abc import Mapping
from decimal import Decimal,InvalidOperation
import re
from .errors import Invalid

SALARY_FIELDS=('salary_min','salary_max','salary_period','salary_currency')
QUANTUM=Decimal('0.0001')
MAXIMUM=Decimal('999999999999999.9999')  # SQL decimal(19,4), no implicit rounding.


def amount(value):
    if value is None or isinstance(value,str) and not value.strip(): return None
    if isinstance(value,bool) or not isinstance(value,(str,int,float,Decimal)):
        raise Invalid('Salary must be a non-negative decimal amount')
    try:
        text=str(value).strip()
        if len(text)>64: raise Invalid('Salary amount exceeds supported precision')
        number=Decimal(text)
        if not number.is_finite() or number<0 or number>MAXIMUM or number!=number.quantize(QUANTUM):
            raise Invalid('Salary must fit decimal(19,4) without rounding')
        # Fixed decimal text is lossless in Jobs/results JSON and SQL parameters.
        return format(number.copy_abs(),'f')  # Normalize negative zero, not actual negatives.
    except (InvalidOperation,ValueError): raise Invalid('Invalid salary amount') from None


def salary_values(record):
    low=amount(record.get('salary_min')); high=amount(record.get('salary_max'))
    if high is not None and (low is None or Decimal(high)<Decimal(low)):
        raise Invalid('A salary range needs a minimum and maximum >= minimum; use minimum for a single amount')
    period=record.get('salary_period'); currency=record.get('salary_currency')
    if period is not None:
        if not isinstance(period,str): raise Invalid('Invalid salary period')
        period=period.strip().lower() or None
        if period not in (None,'hourly','annual'): raise Invalid('Salary period must be hourly or annual')
    if currency is not None:
        if not isinstance(currency,str): raise Invalid('Invalid salary currency')
        currency=currency.strip().upper() or None
        if currency is not None and not re.fullmatch('[A-Z]{3}',currency): raise Invalid('Recorded three-letter currency code required')
    return dict(zip(SALARY_FIELDS,(low,high,period,currency)))


def _display_amount(value):
    whole,_,fraction=format(Decimal(value),',f').partition('.')
    fraction=fraction.rstrip('0')
    return whole+('.'+fraction.ljust(2,'0') if fraction else '')


def salary_display(record):
    if not isinstance(record,Mapping): return 'Salary not provided.'
    if record.get('salary_min') is None and record.get('salary_max') is None:
        return 'Salary not provided.'
    try:
        values=salary_values(record)
        if values['salary_min'] is None: return 'Salary not provided.'
        text=_display_amount(values['salary_min'])
        if values['salary_max'] is not None: text+='–'+_display_amount(values['salary_max'])
        if values['salary_currency']: text=values['salary_currency']+' '+text
        if values['salary_period']: text+=' per '+('hour' if values['salary_period']=='hourly' else 'year')
        return text
    except Invalid: return 'Salary unavailable.'  # Corrupt/unsupported old data never fabricates a value.
