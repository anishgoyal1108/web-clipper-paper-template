#!/usr/bin/env python3
"""Generate Paper.json, the Obsidian Web Clipper "Paper" template (Web Clipper 1.7.x template syntax).

    python3 Paper.gen.py        # rewrites Paper.json next to this file
then Web Clipper settings -> Templates -> Import -> Paper.json (and delete the old Paper template).
The settings a vault is likely to change are the constants right below the imports.

Engine facts this relies on (read from the 1.7.1 source and checked against its renderer):
- A `selector:` token runs to the next `|`, `}}` or `%}`, so `selector:A ?? selector:B` is one broken
  selector: each selector gets its own {% set %}, and `??` (lowest precedence, not allowed inside
  parentheses) picks the first non-empty value.
- `selector:a, b` returns matches in document order, not priority order.
- The note name and the body render concurrently against one shared variable object, so every
  variable is write-once: whichever field writes a name writes the same value.
- There are no Web Clipper properties; the body writes the YAML frontmatter itself. Firefox counts the
  8192-byte storage.sync item quota in UTF-8 bytes of the lz-string-compressed template, and every
  property would repeat its metadata block. Keep the stored size under ~7.5 KB (it was 7.1 KB).
- `%}` trims the spaces/tabs and one newline after it (only when the branch is skipped), so separators
  sit before tags and every line ends with unconditional text.
- Backslashes in string literals are eaten unless doubled, hence [.] [0-9] [*] in the regexes.
"""
import json, sys

# --- settings ---------------------------------------------------------------------------------------
FOLDER = 'Literature/Inbox'   # vault folder new notes go to
CALLOUT = 'quote'             # callout type for web highlights and the selection
# An EZproxy-style login prefix adds a "Library access" link to every non-arXiv note, e.g.
# 'https://proxy.example.edu/login?url='. Empty leaves the link out.
PROXY = ''
PROXY_LABEL = 'Library access'
HINT = ''                     # an optional last line for the Source callout, e.g. what to do next

def S(v, css, filt='|first'):
    return f'{{% set {v} = selector:{css}?content{filt} %}}'

TITLE = (S('t1', 'meta[name="citation_title"]') + S('t2', 'meta[name="dc.title" i]')
         + S('t3', 'meta[property="og:title"]')
         + '{% set t4 = t1 ?? t2 ?? schema:headline ?? t3 ?? title %}'
         + r'{% set tt = t4|replace:"/\\s+/g":" "|replace:"/^Paper page - /":""|trim %}')

AUTHORS = (S('a1', 'meta[name="citation_author"]', '') + S('a2', 'meta[name="dc.creator" i]', '')
           + '{% set a3 = schema:author[*].name %}'
           + S('a4', 'meta[name="citation_authors"]')  # PubMed: "Jumper J;Evans R"
           + '{% if a4 %}{% set a5 = a4|split:"[ ]*;[ ]*"'
             r'|replace:"/(?<=\\x22)([^\\x22]+?) ([A-Z]{1,3})(?=\\x22)/g":"$2 $1" %}{% endif %}'
           + '{% set au = a1 ?? a2 ?? a3 ?? a5 %}')

DOI = (S('d1', 'meta[name="citation_doi"]') + S('d2', 'meta[name="prism.doi"]')
       + S('d3', 'meta[name="dc.identifier" i][scheme="doi" i]')
       + S('d4', 'meta[name="dc.identifier" i][content*="10."]')
       + '{% set d6 = d1 ?? d2 ?? d3 ?? d4 ?? "" %}'
       + r'{% set d7 = d6|replace:"/^(?:.*?(10[.][0-9]{4,9}/[^ ]+))?.*$/":"$1"|trim %}'
       # DOI in the URL path (Atypon /doi/..., Springer /article/..., IOP, bioRxiv, ...)
       + r'{% set d8 = url|replace:"/^(?:.*?/(10[.][0-9]{4,9}/[^?#]+))?.*$/":"$1"'
         r'|replace:"/([/](abstract|full|fulltext|meta|pdf|epdf|epub|html|summary|references)|[.](full|short|pdf))$/":""'
         r'|decode_uri|replace:"/^(10[.]1101/.+?)v[0-9]+$/":"$1" %}'
       + '{% set doi = d7 ?? d8 %}')

ARXIV = (S('x1', 'meta[name="citation_arxiv_id"]')
         + r'{% set x2 = url|replace:"/^(?:.*?(?:arxiv|alphaxiv)[.]org/(?:abs|pdf|html|format|overview)/([^?#]+))?.*$/":"$1" %}'
         + r'{% set x3 = url|replace:"/^(?:.*?huggingface[.]co/papers/([^?#/]+))?.*$/":"$1" %}'
         + '{% set x5 = x1 ?? x2 ?? x3 ?? "" %}'
         + '{% set arxiv = x5|replace:"/[/]$/":""|replace:"/[.]pdf$/":""|replace:"/v[0-9]+$/":"" %}')

YEAR = (''.join(S(f'y{i}', f'meta[name="{n}"]') for i, n in enumerate(
            ['citation_publication_date', 'citation_date', 'prism.publicationDate', 'citation_online_date']))
        + S('y4', 'meta[name="dc.date" i]')
        + '{% set y7 = y0 ?? y1 ?? y2 ?? y4 ?? schema:datePublished ?? y3 ?? published ?? "" %}'
        + r'{% set year = y7|replace:"/^(?:.*?([12][0-9]{3}))?.*$/":"$1" %}')

VENUE = (''.join(S(f'v{i}', f'meta[name="{n}"]') for i, n in enumerate(
             ['citation_journal_title', 'citation_conference_title', 'citation_inbook_title',
              'prism.publicationName', 'citation_publisher']))
         + S('v5', 'meta[property="og:site_name"]')
         # Atypon journals (Science, PNAS, ACS, Wiley) only name the journal in og:site_name
         + '{% set vv = v0 ?? v1 ?? v2 ?? v3 ?? v5 ?? v4 ?? site ?? "" %}'
         + '{% set venue = vv|replace:"/^(arXiv[.]org|huggingface[.]co|alphaXiv)$/":"arXiv"|trim %}')

ABS_DOM = ('#abstract, .abstract, .acl-abstract, .paper-abstract + p, section[role="doc-abstract"], '
           '#Abs1-content, .abstract-text')
ABSTRACT = (S('b1', 'meta[name="citation_abstract"]') + S('b2', 'meta[name="dc.description" i]')
            + S('b3', 'meta[name="dcterms.abstract" i]') + f'{{% set b4 = selector:{ABS_DOM}|first %}}'
            + S('b5', 'meta[property="og:description"]') + S('b6', 'meta[name="description"]')
            + '{% set b7 = b1 ?? b2 ?? b3 ?? schema:abstract ?? b4 ?? b5 ?? b6 ?? "" %}'
            + r'{% set abs = b7|replace:"/<[/]?jats:[^>]*>/g":""|replace:"/\\s+/g":" "|trim'
              r'|replace:"/^Abstract(?=[A-Z:. ])[:.]?[ ]*/":""|replace:"/^Join the discussion on this paper page.*$/":"" %}')

PDF = S('pdf', 'meta[name="citation_pdf_url"]')

LASTNAME = ('{% set a0 = au|first|trim %}'
            '{% if a0 contains "," %}{% set ln = a0|split:","|first|trim %}{% else %}{% set ln = a0|split:" "|last %}{% endif %}')

BLOCKS = dict(title=TITLE, authors=AUTHORS, doi=DOI, arxiv=ARXIV, year=YEAR, venue=VENUE,
              abstract=ABSTRACT, pdf=PDF, lastname=LASTNAME)
DEPS = dict(lastname={'authors'})

def meta(*parts):
    need = set(parts)
    for p in parts: need |= DEPS.get(p, set())
    return ''.join(BLOCKS[k] for k in BLOCKS if k in need)  # fixed order, so repeats compress

# "Last, First" -> "First Last" on each element of a JSON list (or a lone string)
FLIP = r'|replace:"/(?<=^|\\x22)[ ]*([^\\x22,\\[\\]]+?), ([^\\x22]+?)[ ]*(?=\\x22|$)/g":"$2 $1"'
# "First Middle Last" -> "Last" (after FLIP)
LAST = r'|replace:"/(?<=^|\\x22)[^\\x22\\[\\]]* ([^\\x22 \\[\\]]+)(?=\\x22|$)/g":"$1"'

# No Web Clipper properties (see the docstring): the body writes the frontmatter.
properties = []

note_name = (meta('title', 'year', 'lastname')
             + '{% if ln %}{{ln}} - {% endif %}{% if year %}{{year}} - {% endif %}{{tt|slice:0,150}}')

# Web highlights -> one callout each with a text-fragment
# link back to the passage. On the JSON list: protect LaTeX "\n..." commands (\nabla, \nu; the template
# filter turns every backslash-n into a newline), quote continuation lines, render, drop empty notes, restore.
HL = ('{{highlights|fragment_link:"↗"'
      r'|replace:"/[\\\\][\\\\]n/g":"⟦bsn⟧"'
      r'|replace:"/[\\\\]n/g":"\\\\n> "'
      '|template:"> [!' + CALLOUT + '] web\\n> ${text}\\n>\\n> **Note:** ${notes}"'
      r'|replace:"/\\n>\\n> [*][*]Note:[*][*][ ]*(?=\\n|$)/g":""'
      r'|replace:"⟦bsn⟧":"\\\\n"'
      '}}')

body = (meta('title', 'authors', 'doi', 'arxiv', 'year', 'venue', 'abstract', 'pdf')
        + '{% if au %}{% set c_list = au|join:"⁂"|split:"⁂" %}{% set c_n = c_list|length %}'
          '{% set c_names = c_list' + FLIP + LAST + ' %}{% endif %}'
        + '{% set c_t = tt|split:"⁂"|replace:"/^.(.*).$/":"$1" %}{% set c_v = venue|split:"⁂"|replace:"/^.(.*).$/":"$1" %}'
        + '{% set c_q = tt|replace:"/[^A-Za-z0-9 ._-]+/g":" "|trim|replace:"/[ ]+/g":"+" %}'
        + '---\ntype: literature\ntitle: {{c_t}}\naliases: [{{c_t}}]\n'
          'authors: {% if au %}{{c_list' + FLIP + '}}{% else %}[]{% endif %}\n'
          'year: {{year}}\nvenue: {{c_v}}\ndoi: "{{doi}}"\narxiv: "{{arxiv}}"\nurl: "{{url}}"\npdf_url: "{{pdf}}"\n'
          'topic: ""\nstatus: inbox\nadded: {{date|date:"YYYY-MM-DD"}}\ntags:\n  - literature\n---\n'
          '# {{tt}}\n\n'
        '> [!info] Source\n'
        '> {% if au %}{{c_names|slice:0,3|join:", "}} {% if c_n > 3 %}et al. {% endif %}— {% endif %}'
        '{% if venue %}*{{venue}}*{% endif %}{% if venue and year %}, {% endif %}{{year}}.\n'
        '> {% if doi %}[doi:{{doi}}](https://doi.org/{{doi}}) · {% endif %}'
        '{% if arxiv %}[arXiv:{{arxiv}}](https://arxiv.org/abs/{{arxiv}}) · {% endif %}'
        '{% if pdf %}[PDF]({{pdf}}) · {% elseif arxiv %}[PDF](https://arxiv.org/pdf/{{arxiv}}) · {% endif %}'
        # library proxy: off campus it asks for a login, then opens the page with the library's subscription
        + (('{% if venue != "arXiv" %}[' + PROXY_LABEL + '](' + PROXY + '{{url}}) · {% endif %}') if PROXY else '')
        + '[Page]({{url}})\n'
        '> {% if arxiv %}[alphaXiv](https://www.alphaxiv.org/abs/{{arxiv}}) · {% endif %}'
        '{% if doi %}[Semantic Scholar](https://api.semanticscholar.org/DOI:{{doi}}) · '
        '{% elseif arxiv %}[Semantic Scholar](https://api.semanticscholar.org/arXiv:{{arxiv}}) · {% endif %}'
        '{% if doi %}[Unpaywall](https://unpaywall.org/{{doi}}) · {% endif %}'
        '[Google Scholar](https://scholar.google.com/scholar?q={{c_q}})\n'
        + (('> ' + HINT + '\n\n') if HINT else '\n')
        + '{% if abs %}> [!abstract]- Abstract\n> {{abs}}\n\n{% endif %}'
        # persist blocks, so a Zotero Integration import into this file later keeps what is written here
        '## Summary\n%% begin summary %%\n\n%% end summary %%\n\n'
        '## Highlights\n%% begin highlights %%\n'
        '{% if highlights or selection %}### Clipped {{date|date:"YYYY-MM-DD"}}\n\n'
        '{% if highlights %}' + HL + '\n\n{% endif %}'
        '{% if selection %}> [!' + CALLOUT + '] selection\n{{selection|blockquote}}\n\n{% endif %}'
        '{% endif %}'
        '%% end highlights %%\n\n'
        '## My notes\n%% begin notes %%\n\n%% end notes %%\n')

TRIGGERS = [
    # preprint servers
    '/^https://(www.|export.)?(arxiv.org/(abs|html)|alphaxiv.org/(abs|overview)|huggingface.co/papers|chemrxiv.org'
    '|preprints.opticaopen.org|techrxiv.org|researchsquare.com/article|preprints.org/manuscript|papers.ssrn.com'
    '|osf.io/preprints|essopenarchive.org|authorea.com|([a-z0-9-]+.)?hal.science|zenodo.org/records|scipost.org)/',
    # journals whose article URLs carry no DOI (physics, optics, general science)
    '/^https://(www.)?(journals.aps.org|opg.optica.org|osapublishing.org|pubs.aip.org|quantum-journal.org/papers'
    '|nature.com/articles|sciencedirect.com/science/article|cell.com|academic.oup.com|cambridge.org/core'
    '|mdpi.com/[0-9]|elifesciences.org/articles|researching.cn|oejournal.org|jstage.jst.go.jp/article'
    '|jstor.org/stable|projecteuclid.org/journals|ams.org/journals|osti.gov|ui.adsabs.harvard.edu/abs'
    '|inspirehep.net/literature)/',
    # EE, CS, ML venues and indexes
    '/^https://(www.)?(ieeexplore.ieee.org/(abstract/)?document|openreview.net/forum|proceedings.(neurips.cc|mlr.press)'
    '|papers.nips.cc|jmlr.org/papers|openaccess.thecvf.com|aclanthology.org|ojs.aaai.org|ijcai.org/proceedings'
    '|usenix.org/conference|ecva.net/papers|(pubmed|pmc).ncbi.nlm.nih.gov|ncbi.nlm.nih.gov/pmc|europepmc.org/article'
    '|semanticscholar.org/paper|researchgate.net/publication)/',
    # anything with a DOI in its path or ?id= (Science, PNAS, Wiley, ACS, APS, IOP, SPIE, Springer, De Gruyter,
    # T&F, SAGE, ACM, bioRxiv, Frontiers, PLOS, ...)
    '/^https?://[^?#]+/10[.][0-9]{4,9}/|[?&]id=10[.][0-9]{4,9}//',
    'schema:@ScholarlyArticle',
    'schema:@WebPage.mainEntity.@type=ScholarlyArticle',
]

template = {
    'schemaVersion': '0.1.0',
    'name': 'Paper',
    'behavior': 'create',
    'noteNameFormat': note_name,
    'path': FOLDER,
    'noteContentFormat': body,
    'properties': properties,
    'triggers': TRIGGERS,
}

import os
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Paper.json')
with open(out, 'w', encoding='utf-8') as f:
    json.dump(template, f, indent=2, ensure_ascii=False)
    f.write('\n')
print('wrote', out)
