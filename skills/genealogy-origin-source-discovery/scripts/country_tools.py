#!/usr/bin/env python3
"""Offline country starter lookup. Produces leads, never claims to search archives."""
import argparse
from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlparse

DATABASE = Path(__file__).resolve().parents[1] / 'assets' / 'countries'
STRUCTURED_SOURCES = Path(__file__).resolve().parents[1] / 'references' / 'sources'
KINDS = {'repository', 'catalogue', 'request_service', 'civil_authority', 'directory', 'digital_library', 'guide'}
# Record families a source can serve. --family takes one of these; it is not a surname.
RECORD_FAMILIES = ('civil', 'household', 'institutional', 'legal', 'migration', 'military', 'press', 'religious')
FAMILY_ALIASES = {'parish': 'religious', 'notarial': 'legal', 'emigration': 'migration', 'newspapers': 'press'}
ACCESS_TYPES = ('online', 'browser_only', 'on_request', 'paid')
SOURCE_FIELDS = {'id', 'name', 'places', 'from_year', 'to_year', 'record_family', 'access', 'url', 'note'}
QUERY_NOTE = 'Place, region and period fill the search queries; they do not filter the starter sources.'


def normal(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', value.casefold())
                   if not unicodedata.combining(c)).strip()


def index(database=DATABASE):
    return json.loads((database / 'index.json').read_text(encoding='utf-8'))


def read_profile(item, database=DATABASE):
    # Only paths named by validated country codes are accepted, never user paths.
    if not re.fullmatch('[A-Z]{2}', item['code']) or item['path'] != item['code'] + '.json':
        raise ValueError('Invalid country profile path')
    return json.loads((database / item['path']).read_text(encoding='utf-8'))


def lookup(country, database=DATABASE):
    needle = normal(country)
    for item in index(database)['countries']:
        if needle in {normal(s) for s in [item['code'], item['name'], *item['aliases']]}:
            return read_profile(item, database)
    return None


def validate(database=DATABASE):
    errors = []
    seen_codes, seen_sources, seen_aliases = set(), set(), {}
    data = index(database)
    for item in data['countries']:
        code = item['code']
        if code in seen_codes:
            errors.append(f'Duplicate country code: {code}')
        seen_codes.add(code)
        profile = read_profile(item, database)
        for field in ('name', 'native_name', 'languages', 'search_terms', 'first_steps', 'jurisdiction_questions', 'query_templates', 'sources'):
            if not profile.get(field):
                errors.append(f'{code}: missing/empty {field}')
        if profile.get('code') != code or profile.get('starter_status') != 'seed_only':
            errors.append(f'{code}: incorrect identity or starter status')
        if profile.get('name') != item['name'] or profile.get('aliases') != item['aliases']:
            errors.append(f'{code}: index/profile mismatch')
        date.fromisoformat(profile['last_reviewed'])
        for alias in [code, item['name'], *item['aliases']]:
            key = normal(alias)
            if key in seen_aliases and seen_aliases[key] != code:
                errors.append(f'Ambiguous alias: {alias}')
            seen_aliases[key] = code
        for source in profile['sources']:
            sid = source['id']
            if sid in seen_sources or not sid.startswith(code + '-'):
                errors.append(f'{code}: duplicate or foreign source ID {sid}')
            seen_sources.add(sid)
            if source['kind'] not in KINDS:
                errors.append(f'{sid}: unknown role')
            if source['coverage_status'] != 'not_assessed_for_person':
                errors.append(f'{sid}: starter must not claim person-specific coverage')
            for field in ('name', 'purpose', 'record_families', 'access', 'fallback'):
                if not source.get(field):
                    errors.append(f'{sid}: missing {field}')
            for family in source.get('record_families', []):
                if family not in RECORD_FAMILIES:
                    errors.append(f'{sid}: unknown record family {family}')
            check = source['verification']
            date.fromisoformat(check['checked_on'])
            if check['method'] not in ('official_search_result', 'official_page'):
                errors.append(f'{sid}: unknown verification method')
            urls = [source['url'], check['evidence_url']]
            notice = source.get('service_notice')
            if notice:
                date.fromisoformat(notice['observed_on'])
                urls.extend([notice['evidence_url'], notice['fallback_url']])
            for url in urls:
                parsed = urlparse(url)
                if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
                    errors.append(f'{sid}: invalid public HTTPS URL')
        for template in profile['query_templates']:
            try:
                template.format(place='PLACE', region='REGION', period='PERIOD')
            except (KeyError, ValueError):
                errors.append(f'{code}: invalid query template')
    errors.extend(load_structured(database)[1])
    return errors


def place_key(value):
    return ' '.join(normal(value).split())


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def structured_errors(data, codes):
    if not isinstance(data, dict) or set(data) != {'code', 'places', 'sources'}:
        return ['expected an object with code, places and sources']
    code = data['code']
    if not isinstance(code, str) or code not in codes:
        return [f'unknown country code {code!r}']
    errors = []
    places = data['places']
    if not isinstance(places, dict):
        return ['places must map each group to a list of names']
    for group, names in places.items():
        if not nonempty(group) or group == '*' or not isinstance(names, list) or not names or not all(
                nonempty(n) and n != '*' for n in names):
            errors.append(f'{code}: invalid place names for {group!r}')
    sources = data['sources']
    if not isinstance(sources, list) or not sources:
        return errors + [f'{code}: sources must be a non-empty list']
    seen = set()
    for i, source in enumerate(sources):
        where = f'{code}: source {i + 1}'
        if not isinstance(source, dict):
            errors.append(f'{where}: expected an object')
            continue
        missing, extra = SOURCE_FIELDS - set(source), set(source) - SOURCE_FIELDS
        if missing or extra:
            errors.append(f'{where}: missing fields {sorted(missing)}, unknown fields {sorted(extra)}')
            continue
        sid = source['id']
        if not nonempty(sid) or not sid.startswith(code + '-') or sid in seen:
            errors.append(f'{where}: duplicate or invalid id {sid!r}')
        else:
            seen.add(sid)
            where = sid
        for field in ('name', 'note'):
            if not nonempty(source[field]):
                errors.append(f'{where}: {field} must be non-empty text')
        covered = source['places']
        if not isinstance(covered, list) or not covered or not all(
                isinstance(p, str) and (p == '*' or p in places) for p in covered):
            errors.append(f'{where}: places must be "*" or keys of the country places')
        elif '*' in covered and len(covered) > 1:
            errors.append(f'{where}: "*" cannot be combined with other places')
        years = [source['from_year'], source['to_year']]
        if not all(y is None or (type(y) is int and 1 <= y <= 9999) for y in years):
            errors.append(f'{where}: years must be integers from 1 to 9999 or null')
        elif None not in years and years[0] > years[1]:
            errors.append(f'{where}: from_year is after to_year')
        if source['record_family'] not in RECORD_FAMILIES:
            errors.append(f'{where}: unknown record family {source["record_family"]!r}')
        if source['access'] not in ACCESS_TYPES:
            errors.append(f'{where}: unknown access type {source["access"]!r}')
        url = source['url']
        try:
            parsed = urlparse(url) if isinstance(url, str) else None
            valid_url = parsed and parsed.scheme == 'https' and parsed.hostname and not parsed.username and not parsed.password
        except ValueError:
            valid_url = False
        if not valid_url:
            errors.append(f'{where}: invalid public HTTPS URL')
    return errors


def load_structured(database=DATABASE):
    """Read the bundled per-country coverage files. A replacement country database has none."""
    if Path(database).resolve() != DATABASE.resolve():
        return {}, []
    codes = {item['code'] for item in index(database)['countries']}
    found, errors = {}, []
    for path in sorted(STRUCTURED_SOURCES.glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            errors.append(f'{path.name}: {exc}')
            continue
        problems = structured_errors(data, codes)
        if not problems and data['code'] in found:
            problems.append(f'duplicate structured sources for {data["code"]}')
        if problems:
            errors.extend(f'{path.name}: {e}' for e in problems)
        else:
            found[data['code']] = data
    return found, errors


def parse_period(period):
    match = re.fullmatch(r'\s*([0-9]{1,4})\s*(?:[-\u2013]\s*([0-9]{1,4})\s*)?', period)
    if match:
        start = int(match[1])
        end = int(match[2]) if match[2] else start
        if 1 <= start <= end:
            return start, end
    raise ValueError(f'--period takes a year or an inclusive range, such as 1873 or 1840-1870: {period!r}')


def filter_structured(profile, data, place, region, period, family, limit):
    notes = []
    entries = []
    requested = parse_period(period) if period else None
    country_names = {place_key(n) for n in [profile['code'], profile['name'], profile['native_name'], *profile['aliases']]}
    location = ', '.join(v for v in (place, region) if v)
    parts = [place_key(p) for p in re.split(r'[,;]', location) if p.strip()]
    local = [p for p in parts if p not in country_names]
    groups = {group: {place_key(n) for n in [group, *names]} for group, names in data['places'].items()}
    matched = set(groups)
    recognised = False
    for part in local:
        candidates = {group for group, names in groups.items() if part in names}
        if candidates:
            matched &= candidates
            recognised = True
    if local and not recognised:
        matched = set()
    if recognised and not matched:
        notes.append(f'Place {place!r} and region {region!r} conflict; only nationwide sources are shown.'
                     if place and region else
                     f'Parts of the location {location!r} conflict; only nationwide sources are shown.')
    elif recognised and len(matched) > 1:
        candidates_text = ', '.join(group for group in groups if group in matched)
        notes.append(f'Warning: place {location!r} is ambiguous between regions: {candidates_text}. '
                     'Sources for all of these regions are included; pass --region to choose one.')
    if local and not recognised:
        notes.append(f'Place {location!r} is not listed in the {profile["name"]} coverage data; only nationwide sources are shown. '
                     'Pass a known --region, or add it to --place after a comma, to include regional sources.')
    for source in data['sources']:
        covered = source['places']
        if location and '*' not in covered and local:
            if not matched.intersection(covered):
                continue
        if requested:
            start, end = requested
            if ((source['to_year'] is not None and source['to_year'] < start)
                    or (source['from_year'] is not None and source['from_year'] > end)):
                continue
        if family and source['record_family'] != family:
            continue
        entries.append(dict(source, coverage_status='not_assessed_for_person'))
    if location:
        entries.sort(key=lambda s: '*' in s['places'])
    count = '1 matching entry' if len(entries) == 1 else f'{len(entries)} matching entries'
    notes.insert(0, f'Filtered sources: {count} in the {profile["name"]} coverage data.')
    if not entries:
        notes.append('No structured source matches these filters. This does not mean that no records exist; continue discovery.')
    chosen = entries[:limit]
    return {'country': profile['name'], 'code': profile['code'], 'status': 'filtered_sources',
            'scope': {'place': place or 'not yet established', 'region': region or 'not yet established',
                      'period': period or 'not yet established', 'record_family': family or 'not yet selected'},
            'sources': chosen, 'remaining_source_count': len(entries) - len(chosen),
            'next_steps': profile['first_steps'], 'jurisdiction_questions': profile['jurisdiction_questions'],
            'queries': [q.format(place=place or '[locality]', region=region or '[region]', period=period or '[period]')
                        for q in profile['query_templates']],
            'notes': notes,
            'notice': 'Starting points only. No searches or transactions were performed; verify locality, period, holdings and access at use time.'}


def plan(country, place='', region='', period='', family='', limit=3, database=DATABASE, today=None):
    if limit < 1:
        raise ValueError('limit must be positive')
    family = FAMILY_ALIASES.get(family, family)
    if family and family not in RECORD_FAMILIES:
        raise ValueError(f'--family takes a record family, not a surname: {family!r}. Use one of: ' + ', '.join(RECORD_FAMILIES) + '.')
    notes = [QUERY_NOTE] if place or region or period else []
    profile = lookup(country, database)
    if not profile:
        return {'country': country, 'status': 'discovery_required', 'sources': [],
                'next_steps': ['Resolve the event locality and historical jurisdiction from evidence.',
                               'Find official national and regional archive directories in the relevant languages.',
                               'Identify the record creator and custodian; verify collection dates, survival and access.',
                               'Save a sourced country profile and person-specific portfolio.'],
                'queries': [f'{country} {place} {region} official archives genealogy {period}'.strip()],
                'notes': notes + ([f'--family {family} has no effect without a starter profile.'] if family else []),
                'notice': 'No starter profile yet. Continue discovery; do not substitute a neighbouring country or infer origin from a surname.'}
    if place or region or period or family:
        structured, errors = load_structured(database)
        if errors:
            raise ValueError('; '.join(errors))
        if profile['code'] in structured:
            return filter_structured(profile, structured[profile['code']], place, region, period, family, limit)
    today = today or date.today()
    entries = profile['sources']
    if family:
        # Relevant record family first. Directories remain useful discovery routes.
        carrying = sum(family in s['record_families'] for s in entries)
        if carrying == 0:
            notes.append(f'--family {family} has no effect: no {profile["name"]} starter source lists it.')
        elif carrying == len(entries):
            notes.append(f'--family {family} has no effect: every {profile["name"]} starter source lists it, so the order is unchanged.')
        entries = sorted(entries, key=lambda s: (family not in s['record_families'], s['kind'] != 'directory'))
    chosen = []
    for source in entries[:limit]:
        source = dict(source)
        checked = date.fromisoformat(source['verification']['checked_on'])
        source['refresh_due'] = today > checked + timedelta(days=90) or bool(source['service_notice'])
        chosen.append(source)
    return {'country': profile['name'], 'code': profile['code'], 'status': 'starter_leads',
            'scope': {'place': place or 'not yet established', 'region': region or 'not yet established',
                      'period': period or 'not yet established', 'record_family': family or 'not yet selected'},
            'sources': chosen, 'remaining_source_count': max(0, len(entries) - len(chosen)),
            'next_steps': profile['first_steps'], 'jurisdiction_questions': profile['jurisdiction_questions'],
            'queries': [q.format(place=place or '[locality]', region=region or '[region]', period=period or '[period]')
                        for q in profile['query_templates']],
            'notes': notes,
            'notice': 'Starting points only. No searches or transactions were performed; verify locality, period, holdings and access at use time.'}


def add_filters(parser):
    parser.add_argument('--place', default='', help='Locality, optionally followed by a comma and region. Fills the search queries and filters sources where country coverage data exists.')
    parser.add_argument('--region', default='', help='Region or district. Fills the search queries and filters sources where country coverage data exists.')
    parser.add_argument('--period', default='', help='Year or inclusive range, for example 1873 or 1840-1870. Fills the search queries and filters sources where country coverage data exists.')
    parser.add_argument('--family', default='', help='Record family, not a surname. Filters countries with coverage data; otherwise lists matching sources first. One of: ' + ', '.join(RECORD_FAMILIES) + '. Aliases: ' + ', '.join(FAMILY_ALIASES) + '.')


def text(result):
    lines = [f'{result["country"]}: where to start', '']
    for source in result['sources']:
        if result.get('status') == 'filtered_sources':
            covered = ', '.join(result['country'] + ' (nationwide)' if p == '*' else p for p in source['places'])
            start = str(source['from_year']) if source['from_year'] is not None else 'unspecified'
            end = str(source['to_year']) if source['to_year'] is not None else 'unspecified'
            lines += [f'{source["name"]} ({source["record_family"]})', source['note'],
                      f'Coverage: {covered}; years {start} to {end}; access {source["access"].replace("_", " ")}.',
                      source['url'], '']
            continue
        lines += [f'{source["name"]} ({source["kind"].replace("_", " ")})', source['purpose'], source['url']]
        if source['refresh_due']:
            lines.append('Recheck availability before use.')
        lines.append('')
    if 'scope' in result:
        scope = result['scope']
        lines.append(f'Scope: place {scope["place"]}; region {scope["region"]}; period {scope["period"]}; record family {scope["record_family"]}.')
    lines.append('Search queries:')
    lines += ['- ' + q for q in result['queries']]
    lines += result['notes']
    lines.append('Next step: ' + result['next_steps'][0])
    lines.append(result['notice'])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, default=DATABASE)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('validate')
    ls = sub.add_parser('list'); ls.add_argument('--json', action='store_true')
    show = sub.add_parser('show'); show.add_argument('country')
    add_filters(show)
    show.add_argument('--limit', type=int, default=3); show.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    try:
        errors = validate(args.database)
        if errors:
            raise ValueError('; '.join(errors))
        if args.command == 'validate':
            print(json.dumps({'valid': True, 'country_count': len(index(args.database)['countries'])}))
        elif args.command == 'list':
            rows = index(args.database)['countries']
            print(json.dumps(rows, ensure_ascii=False, indent=2) if args.json else
                  '\n'.join(f'{r["code"]}: {r["name"]}' for r in rows) + '\nOther countries: discover sources as needed.')
        else:
            result = plan(args.country, args.place, args.region, args.period, args.family, args.limit, args.database)
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print(text(result))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print('Country lookup could not complete: ' + str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
