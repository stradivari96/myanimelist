import re
import sys
import httpx

URL_ANIMELIST = 'https://myanimelist.net/animelist/{}/load.json?offset={}&status=7'
PAGE_SIZE = 300
# Don't pretend to be a browser: MAL answers fake browser headers with a bot challenge.
HEADERS = {
    'User-Agent': 'generate-covers/1.0',
    'Accept': 'application/json',
}
# The list links to resized covers: /r/192x272/images/anime/1/2.jpg?s=... -> /images/anime/1/2.jpg
COVER_PATTERN = re.compile(r'^(https://[^/]+)(?:/r/\d+x\d+)?(/images/anime/[^?"]+)')


def fetch_animelist(client, username):
    entries = []
    while True:
        r = client.get(URL_ANIMELIST.format(username, len(entries)))
        content_type = r.headers.get('content-type', '')
        if r.status_code != 200 or 'json' not in content_type:
            sys.exit(f"MyAnimeList did not return the list: HTTP {r.status_code}, {content_type}\n{r.text[:300]}")
        page = r.json()
        entries.extend(page)
        if len(page) < PAGE_SIZE:
            return entries


def main(username, output_file):
    with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=30) as client:
        entries = fetch_animelist(client, username)
    print(f"Found {len(entries)} anime for {username}")

    rules = []
    for entry in entries:
        match = COVER_PATTERN.match(entry.get('anime_image_path') or '')
        if match:
            url = match[1] + match[2]
            rules.append(f'#more{entry["anime_id"]}{{background-image: url("{url}");}}\n')
        else:
            print(f"  [{entry['anime_id']}] no cover")

    if not rules:
        sys.exit(f"No covers found, leaving {output_file} untouched")

    with open(output_file, 'w') as f:
        f.writelines(rules)
    print(f"Written {len(rules)} cover rules to {output_file}")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: generate_covers.py <username> [output_file]")
        sys.exit(1)

    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'covers.css')
