import time, requests, random
from bs4 import BeautifulSoup
# Playwright usage is optional and heavy for CI; keep simple demo scraping

def simple_scrape(domain):
    try:
        r = requests.get(domain, timeout=6)
        soup = BeautifulSoup(r.text, 'html.parser')
        title = soup.title.string if soup.title else ''
        return {'domain': domain, 'title': title, 'text_sample': soup.get_text()[:1000]}
    except Exception as e:
        return {'domain': domain, 'error': str(e)}

def fake_ad_api_lookup(competitor_name):
    # placeholder: in prod call SEMrush/SimilarWeb/Meta APIs
    return {'channels': ['google', 'facebook'], 'estimated_spend': random.randint(5000,20000)}

def analyze_text_for_insights(text_sample):
    # placeholder for LLM-based insight generation; return deterministic sample
    return [{'title':'Low CTR on landing', 'explanation':'Ad landing content missing CTA', 'metric':{'name':'ctr','value':0.9,'baseline':2.5}}]

def generate_competitor_report(payload):
    competitor = payload.get('competitor')
    domain = payload.get('domain')
    scraped = simple_scrape(domain) if domain else {}
    api_data = fake_ad_api_lookup(competitor)
    insights = analyze_text_for_insights(scraped.get('text_sample','') or '')
    report = {
        'summary': f'Report for {competitor}',
        'scraped': scraped,
        'ad_api': api_data,
        'insights': insights,
        'generated_at': int(time.time())
    }
    return report
