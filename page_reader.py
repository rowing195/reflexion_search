"""讀取搜尋結果的網頁內文，補足搜尋 API 只給一兩句摘要的問題。

用 Jina Reader（https://r.jina.ai）把網頁轉成純文字，不用金鑰、不用登入。
要讀的網址會送到 Jina，所以不要拿來讀內部網站或帶有權杖的網址。

單獨測試：python page_reader.py https://example.com
"""
import logging
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional

import requests

logger = logging.getLogger(__name__)

JINA_READER = "https://r.jina.ai/"
TIMEOUT = 20
MAX_CHARS = 6000

_LINK_RE = re.compile(r"^連結：(https?://\S+)$", re.M)
_TARGET_ERROR_RE = re.compile(r"^Warning: Target URL returned error \d{3}", re.M)
_BLOCKED_MARKS = ("requiring captcha", "title: just a moment...", "title: attention required! | cloudflare")


def extract_links(search_result: str, limit: int) -> List[str]:
    """從 perform_search 的結果取出前幾個不重複的網址"""
    return list(dict.fromkeys(_LINK_RE.findall(search_result)))[:limit]


def read_page(url: str, max_chars: int = MAX_CHARS) -> Optional[str]:
    """回傳網頁內文；讀不到、網頁回報錯誤或遇到驗證頁時回傳 None"""
    try:
        res = requests.get(JINA_READER + url, headers={"Accept": "text/plain"}, timeout=TIMEOUT)
        res.raise_for_status()
    except requests.RequestException as e:
        logger.warning(f"讀取網頁失敗 {url}: {e}")
        return None

    header, _, content = res.content.decode("utf-8", errors="replace").partition("Markdown Content:")
    content = content.strip()
    if not content or _TARGET_ERROR_RE.search(header) or any(m in header.lower() for m in _BLOCKED_MARKS):
        logger.warning(f"網頁沒有可用內文 {url}")
        return None
    return content[:max_chars]


def add_page_text(search_result: str, count: int) -> str:
    """把前 count 個搜尋結果的內文接在摘要後面；都讀不到時原樣回傳"""
    links = extract_links(search_result, count) if count > 0 else []
    if not links:
        return search_result
    with ThreadPoolExecutor(max_workers=len(links)) as pool:
        pages = [(url, text) for url, text in zip(links, pool.map(read_page, links)) if text]
    logger.info(f"讀到 {len(pages)}/{len(links)} 個網頁的內文")
    return search_result + "".join(f"\n\n【網頁內文】{url}\n{text}" for url, text in pages)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("用法：python page_reader.py <網址>")
    sys.stdout.reconfigure(errors="replace")
    page = read_page(sys.argv[1])
    if page is None:
        sys.exit("讀不到這個網頁的內文")
    print(f"讀到 {len(page)} 個字（最多 {MAX_CHARS}）\n\n{page[:500]}")
