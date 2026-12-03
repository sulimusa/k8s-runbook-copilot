"""Bundled incident synopses, also available in the offline demo image.

No web scraping, credentials, evaluator keys or remote calls are involved.
"""
from ..config import ROOT
from ..ingest.chunk import chunk_document
from ..ingest.parse import parse_file


def incident_chunks():
    chunks = []
    base = ROOT / 'data/incident_knowledge'
    for path in sorted(base.glob('*.md')):
        doc = parse_file(path, path.name)
        chunks.extend(chunk_document(
            doc, source_id='incident-knowledge', license='Apache-2.0', commit_sha='local',
            url='https://github.com/sulimusa/k8s-runbook-copilot/blob/main/data/incident_knowledge/' + path.name))
    return chunks


def with_incidents(chunks):
    # Use current bundled synopses even when a local generated index predates them.
    bundled = incident_chunks()
    if not bundled:
        return list(chunks)
    return [c for c in chunks if c.source_id != 'incident-knowledge'] + bundled
