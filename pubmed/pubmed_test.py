import time
import requests
import xml.etree.ElementTree as ET

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"

# 1. esearch: find PubMed IDs for a query
r = requests.get(
    BASE + "esearch.fcgi",
    params={"db": "pubmed", "term": "spatial transcriptomics brain",
            "retmode": "json", "retmax": 5},
)
r.raise_for_status()
ids = r.json()["esearchresult"]["idlist"]
print("IDs:", ids)

time.sleep(0.4)  # stay under NCBI's rate limit (3 requests/second without an API key)

# 2. efetch: get the records for those IDs (returned as XML)
r = requests.get(
    BASE + "efetch.fcgi",
    params={"db": "pubmed", "id": ",".join(ids), "retmode": "xml"},
)
r.raise_for_status()
root = ET.fromstring(r.content)

# 3. pull out the title, journal, year and abstract
for art in root.findall(".//PubmedArticle"):
    pmid = art.findtext(".//PMID")
    title = "".join(art.find(".//ArticleTitle").itertext())
    journal = art.findtext(".//Journal/Title")
    year = art.findtext(".//JournalIssue/PubDate/Year") or art.findtext(".//JournalIssue/PubDate/MedlineDate")
    abstract = " ".join("".join(a.itertext()) for a in art.findall(".//Abstract/AbstractText"))
    print(f"\nPMID {pmid} | {journal} | {year}")
    print(title)
    print(abstract[:300] + ("..." if len(abstract) > 300 else ""))