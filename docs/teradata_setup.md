# Teradata documentation: controlled demonstration

Use [Teradata's official documentation portal](https://docs.teradata.com/). A relevant
starting page is [Data Mover 20.03 command types](https://docs.teradata.com/r/Enterprise_IntelliFlex_Lake_VMware/Teradata-Data-Mover-User-Guide-20.03/Data-Mover-Command-Line-Interface/Command-Line-Interface-Overview/Data-Mover-Command-Types).
Choose the version that matches your intended demonstration; do not combine different
versions without labeling them.

Public visibility is not permission for unrestricted scraping or redistribution. The
package includes links and ingestion code, not a copied Teradata manual. Review the
site's current terms and any document license before downloading/indexing. Robots rules
are an additional technical control and are not a license grant.

## Preferred procedure

1. Open a small, relevant Data Mover guide or section on the official portal yourself.
2. If a permitted PDF download/export is available, save that file locally.
3. Upload it into OpsLens. Enter its version in the UI. Check the extracted evidence
   before using it to answer a technical question.
4. Ask a question with a specific answer in the selected material: command purpose,
   documented prerequisites, restart restrictions, or status reporting.
5. Inspect the source page and quote. If the answer lacks evidence, obtain the relevant
   section rather than treating model memory as a replacement.

## Optional URL route

Enable public pages in the UI, paste an exact permitted HTML page URL, confirm that you
have checked permission, and click **Fetch and index page**. The loader allows HTTPS only
on exact configured domains, checks DNS destinations and robots directives, and refuses
redirects. It does not render JavaScript, bypass bot controls, log in, or crawl links.

Some documentation portals return an application shell instead of article content. If
the page is blocked, robots rules cannot be read, or extraction fails, use the permitted
local-file route. This is a supported failure mode, not a reason to bypass restrictions.
End-to-end retrieval from the live Teradata portal was not verified in the build environment.

To let the agent fetch that same approved page later, add its **exact URL** to
`approved_urls` in `config/settings.yaml`, set `offline: false`, and restart the app.
The agent cannot invent arbitrary URLs or attach query parameters. It has no general
web-search tool. The explicit ingestion button persists content; an agent live fetch
uses ephemeral evidence and does not silently add sources to the knowledge base.

Once indexed, turn public pages off. Questions over that index continue offline, provided
the local models are already installed. For AFW work use a separate data directory and
keep web access disabled.
