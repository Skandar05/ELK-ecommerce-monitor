import os

from elasticsearch import ConnectionError as ElasticsearchConnectionError
from elasticsearch import ConnectionTimeout as ElasticsearchConnectionTimeout
from elasticsearch import Elasticsearch

elasticsearch_client = None


def connect_elasticsearch():
    global elasticsearch_client

    raw_hosts = os.getenv("ELASTICSEARCH_HOSTS") or os.getenv("ELASTICSEARCH_URL")
    if not raw_hosts:
        raise RuntimeError(
            "Elasticsearch connection failed: "
            "ELASTICSEARCH_HOSTS or ELASTICSEARCH_URL is not configured"
        )

    hosts = [host.strip() for host in raw_hosts.split(",") if host.strip()]
    if not hosts:
        raise RuntimeError("Elasticsearch connection failed: no hosts are configured")

    client = Elasticsearch(hosts=hosts, request_timeout=5)

    try:
        if not client.ping():
            client.close()
            raise RuntimeError("Elasticsearch connection failed: ping was unsuccessful")
    except (ElasticsearchConnectionError, ElasticsearchConnectionTimeout) as error:
        client.close()
        raise RuntimeError(f"Elasticsearch connection failed: {error}") from error

    elasticsearch_client = client
    return client


def close_elasticsearch():
    global elasticsearch_client

    if elasticsearch_client:
        elasticsearch_client.close()
        elasticsearch_client = None