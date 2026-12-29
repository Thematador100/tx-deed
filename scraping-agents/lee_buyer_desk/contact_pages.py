"""Optional user-run Scrapy adapter for explicitly supplied public contact pages."""
import csv
import ipaddress
import json
import re
from urllib.parse import unquote, urlsplit

import scrapy


def public_url(value):
    u = urlsplit(value)
    if u.scheme not in {'https', 'http'} or u.username or u.password or not u.hostname:
        raise ValueError('Expected an HTTP(S) page without credentials')
    host = u.hostname.lower().rstrip('.')
    if '.' not in host or host.endswith(('.internal', '.local', '.localhost', '.lan')) or u.port not in (None,80,443):
        raise ValueError('Use a public business site')
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return value
    if not ip.is_global:
        raise ValueError('Cannot use a local address')
    return value


EMAIL = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE = re.compile(r"(?<!\d)(?:\+?1[.\s-]?)?\(?[2-9]\d{2}\)?[.\s-]?\d{3}[.\s-]?\d{4}(?:\s*(?:x|ext\.?)\s*\d+)?(?!\d)",re.I)


def extract(response, seed):
    results = []
    def add(kind, raw, via):
        if not isinstance(raw, str) or not raw.strip():
            return
        item = dict(type=kind, value=raw.strip(), source=response.url, via=via)
        if item not in results:
            results.append(item)

    for href in response.css('a::attr(href)').getall():
        scheme, _, val = href.strip().partition(':')
        scheme = scheme.lower()
        if scheme in ('mailto','tel','sms','fax'):
            for v in unquote(val.split('?')[0]).split(',') if scheme=='mailto' else [unquote(val.split('?')[0])]:
                add('email' if scheme=='mailto' else 'phone', v, scheme)
    for text in response.xpath('//body//text()[not(ancestor::style or ancestor::script or ancestor::noscript)]').getall():
        for kind, pattern in [('email',EMAIL),('phone',PHONE)]:
            for m in pattern.finditer(text):
                add(kind,m.group(),'page text')
    def structured(node, field=''):
        if isinstance(node,list):
            for v in node:
                structured(v,field)
        elif isinstance(node,dict):
            for k,v in node.items():
                structured(v,k)
        elif field in ('email','telephone','faxNumber'):
            add('email' if field=='email' else 'phone',str(node),'JSON-LD '+field)
    for script in response.css('script[type="application/ld+json"]::text').getall():
        try:
            structured(json.loads(script))
        except (ValueError,RecursionError):
            continue
    return dict(Reference=seed['Reference'], Source=response.url, routes=results,
                input_row=seed, result='review' if results else 'no contact extracted')


class ContactPages(scrapy.Spider):
    name = 'lee_contact_pages'
    custom_settings = dict(ROBOTSTXT_OBEY=True, COOKIES_ENABLED=False, REDIRECT_ENABLED=False,
                           METAREFRESH_ENABLED=False, DOWNLOAD_DELAY=2, CONCURRENT_REQUESTS_PER_DOMAIN=1,
                           RETRY_ENABLED=False, DOWNLOAD_MAXSIZE=5000000, TELNETCONSOLE_ENABLED=False)

    async def start(self):
        with open(self.seeds, encoding='utf-8-sig', newline='') as f:
            for seed in csv.DictReader(f):
                ref = seed['Reference'].strip()
                for url in seed['Source'].splitlines():
                    if not url.strip():
                        continue
                    try:
                        if not re.fullmatch('I[0-9]+',ref):
                            raise ValueError('Missing or invalid Reference')
                        yield scrapy.Request(public_url(url.strip()),cb_kwargs={'seed':dict(seed,Reference=ref)},
                                             errback=self.failed, dont_filter=True)
                    except ValueError as err:
                        yield dict(Reference=ref, Source=url, input_row=seed,result=str(err), routes=[])

    def parse(self,response,seed):
        if not isinstance(response,scrapy.http.HtmlResponse):
            yield dict(Reference=seed['Reference'],Source=response.url,input_row=seed,
                       result='non-HTML response',routes=[])
            return
        yield extract(response,seed)

    def failed(self,failure):
        seed=failure.request.cb_kwargs['seed']
        yield dict(Reference=seed['Reference'],Source=failure.request.url,input_row=seed,
                   result=failure.type.__name__,routes=[])
