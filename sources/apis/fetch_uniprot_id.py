import requests
import json
from typing import List
from utils.logging_config import get_logger

logger = get_logger(__name__)


def fetch_all_gpcr_ids() -> List[str]:
    url = "https://rest.uniprot.org/uniprotkb/search"
    query = "keyword:KW-0297 AND organism_id:9606"
    params = {
        "query": query,
        "fields": "accession",
        "format": "tsv",
        "size": 500
    }

    all_ids = []
    cursor = None
    page = 1

    logger.info("Fetching GPCR IDs from UniProt")
    
    try:
        while True:
            if cursor:
                clean_cursor = cursor.split("&")[0]
                params["cursor"] = clean_cursor
                logger.debug(f"Using cursor for page {page}")

            try:
                response = requests.get(url, params=params, timeout=10)
                response.raise_for_status()
                logger.debug(f"Request success - Status: {response.status_code}")
            except requests.exceptions.Timeout:
                logger.error("Timeout on UniProt request")
                raise
            except requests.exceptions.RequestException as e:
                logger.error(f"Network error: {e}")
                raise

            lines = response.text.strip().split("\n")

            if lines and lines[0].startswith("Entry"):
                lines = lines[1:]

            if not lines or not lines[0].strip():
                logger.info("Pagination complete")
                break

            page_ids = [line.strip() for line in lines if line.strip()]
            all_ids.extend(page_ids)
            logger.info(f"Page {page}: {len(page_ids)} IDs fetched (Total: {len(all_ids)})")

            link_header = response.headers.get("Link")
            if not link_header or "cursor=" not in link_header:
                logger.debug("No next link found")
                break

            try:
                cursor = link_header.split("cursor=")[1].split(">")[0]
                page += 1
            except IndexError:
                logger.debug("Could not extract cursor")
                break

        with open("data/all_uniprot_id.json", "w", encoding="utf-8") as f:
            json.dump(all_ids, f, indent=4, ensure_ascii=False)
        
        logger.info(f"Saved {len(all_ids)} GPCR IDs")
        logger.info("File: data/all_uniprot_id.json")
        
        return all_ids

    except Exception as e:
        logger.error(f"Fatal error during fetch: {e}")
        raise


if __name__ == "__main__":
    try:
        ids = fetch_all_gpcr_ids()
        print(f"{len(ids)} GPCR found")
    except Exception as e:
        print(f"Error: {e}")
        exit(1)



