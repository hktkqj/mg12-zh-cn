"""Extract the bodies of MG2 message pages and preserve their original framing."""
import re

def radio(row):
    return row["id"].startswith("mg2.") and int(row["id"][4:6]) in (*range(3,16),19,20) and row["reference"]!="placeholder"

PREFIX = re.compile(r"^(?:([A-Za-z. ]+)(\\[rs](?:\\[123])?: *[^ \n]* *\n)|(?:\\r\\[12]\n))")
SPLIT = re.compile(r"(\\[wW])")
def pages(row):
    for n,chunk in enumerate(SPLIT.split(row["en"])[::2]):
        match = PREFIX.match(chunk)
        body = chunk[match.end():] if match else chunk
        if not body.strip() or body.strip() in (r"\B08",r"\B12",r"\B-1",r"\S99","n"):
            continue
        yield n, match, body.strip()
