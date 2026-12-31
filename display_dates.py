"""Dates for navigation and metadata only, never the archival transcription."""
import re

MONTHS=('января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря')

def display_date(value):
    value=str(value)
    if '©' in value:return value
    value=re.sub(r'(\d{1,2}\s+(?:'+ '|'.join(MONTHS) +r')),\s*((?:1[6-9]|20)\d{2})',r'\1 \2',value,flags=re.I)
    def date(match):
        day,month,year=map(int,match.group(1,2,3))
        if not 1<=month<=12 or not 1<=day<=31:return match[0]
        return f'{day} {MONTHS[month-1]} {year} г.'
    value=re.sub(r'(?<!\d)(\d{1,2})\.(\d{1,2})\.((?:1[6-9]|20)\d{2})(?:\s*г\.)?',date,value)
    value=re.sub(r'(?<!\d)((?:1[6-9]|20)\d{2})\s*[-–—]\s*((?:1[6-9]|20)\d{2})(?:\s*(?:год(?:ы|ов|ах|ами|а|у|ом)?|гг?\.?)(?![а-яё]))?',r'\1-\2 гг.',value,flags=re.I)
    value=re.sub(r'(?<!\d)((?:1[6-9]|20)\d{2})\s+год(?:а|у|ом)?(?![а-яё])',r'\1 г.',value,flags=re.I)
    def year(match):
        before=value[:match.start()];after=value[match.end():]
        if re.match(r'[-–]е\b|\s*(?:гг?\.|год)',after) or re.match(r'[-–—]\d{4}',after) or re.search(r'\d{4}[-–—]$',before) or re.search(r'№\s*$',before):return match[0]
        return match[0]+' г.'
    value=re.sub(r'(?<!\d)(?:1[6-9]|20)\d{2}(?!\d)',year,value)
    value=re.sub(r'г\.\s*[-–—]\s*(?=\d)','г. – ',value)
    return re.sub(r'(гг?\.)\.',r'\1',value)
