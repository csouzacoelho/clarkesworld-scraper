
import pandas as pd
import requests
import re

from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin

# Request the Clarkesworld homepage

url = 'https://clarkesworldmagazine.com/'

response = requests.get(url, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.content, 'html.parser')

# Extract issue information

issue = soup.find('h1', class_='issue')
issue_text = issue.get_text(strip=True)

match = re.search(r'ISSUE\s+(\d+)\s*[–—-]\s*(.+)', issue_text)

issue_number = int(match.group(1))
publication_date = match.group(2)

# Locate publications

issue_index = soup.find('div', class_='issue-index')
stories = issue_index.find_all('p', class_='story')

publications = []

# Extract publication details

for story in stories:
    link = story.find('a')

    title = link.get_text(strip=True)
    story_url = urljoin(url, link['href'])

    byline = story.find_next_sibling('p', class_='byline')
    authors = byline.find_all('span', class_='authorname')

    author = ', '.join(
        name.get_text(strip=True) for name in authors
    )

    category = story.find_previous(
        'p', class_='section'
    ).get_text(strip=True).lower()

    publications.append({
        'Title': title,
        'Byline': author,
        'URL': story_url,
        'Category': category,
        'Issue Number': issue_number,
        'Publication Date': publication_date
    })

# Validate extracted publications

if not publications:
    raise ValueError('No publications found.')

df_new = pd.DataFrame(publications)

if df_new.replace(r'^\s*$', pd.NA, regex=True).isna().any().any():
    raise ValueError('Missing publication information.')

# Load existing data

csv_path = Path(__file__).resolve().parent / 'clarkesworld_stories.csv'

if csv_path.exists():
    df_old = pd.read_csv(csv_path)
    df_combined = pd.concat([df_old, df_new], ignore_index=True)
else:
    df_combined = df_new

# Remove duplicate publications

df_final = (
    df_combined
    .drop_duplicates(subset='URL', keep='last')
    .reset_index(drop=True)
)

# Save the updated CSV

df_final.to_csv(csv_path, index=False)

print('Issue number:', issue_number)
print('Publication date:', publication_date)
print('Total publications:', len(df_final))
print('Duplicate URLs:', df_final['URL'].duplicated().sum())
