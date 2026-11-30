#!/usr/bin/env python3
"""
jobstep-local: Job Posting Text Extractor
Strips headers, footers, ads, and navigation menus from job posting URLs to extract raw job descriptions using Trafilatura.
"""

import sys
import argparse
import trafilatura

def fetch_jd(url: str) -> str:
    """
    Fetch and extract clean markdown text from a job posting URL.
    """
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        return "Error: Could not fetch URL content."
    text = trafilatura.extract(downloaded, output_format="markdown", include_links=False)
    return text or "Error: Could not parse job text."

def main():
    parser = argparse.ArgumentParser(
        description="Extract clean job description text from a posting URL using Trafilatura",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("url", nargs="?", help="URL of the job posting")
    parser.add_argument("-o", "--output", help="Optional file path to save extracted text")

    args = parser.parse_args()

    if not args.url:
        parser.print_help()
        sys.exit(1)

    extracted_text = fetch_jd(args.url)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(extracted_text)
        print(f"Extracted job text saved to: {args.output}")
    else:
        print(extracted_text)

if __name__ == "__main__":
    main()
