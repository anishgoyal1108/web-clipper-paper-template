// Test harness: render a Web Clipper template against saved HTML, like the popup does
// (every field compiled independently), with optional injected highlights/selection.
import * as fs from 'fs';
import { JSDOM } from 'jsdom';
import DefuddleClass from 'defuddle';
import { createMarkdownContent } from 'defuddle/full';
import { compileTemplate } from './utils/template-compiler';
import { buildVariables, generateFrontmatter, formatPropertyValue } from './utils/shared';
import { sanitizeFileName } from './utils/string-utils';
import { createAsyncResolver, createSelectorProcessor, matchTemplate } from './api';

async function main() {
	const [templatePath, htmlPath, url, highlightsPath, selection] = process.argv.slice(2);
	const template = JSON.parse(fs.readFileSync(templatePath, 'utf-8'));
	const html = fs.readFileSync(htmlPath, 'utf-8');
	const dom = new JSDOM(html, { url });
	const doc = dom.window.document;
	const d = new DefuddleClass(doc as any, { url }).parse();
	const highlights = highlightsPath && highlightsPath !== '-' ? fs.readFileSync(highlightsPath, 'utf-8') : '';
	const variables = buildVariables({
		title: d.title, author: d.author, content: createMarkdownContent(d.content, url), contentHtml: d.content,
		url, fullHtml: html, description: d.description, favicon: d.favicon, image: d.image, published: d.published,
		site: d.site, language: d.language, wordCount: d.wordCount, schemaOrgData: d.schemaOrgData,
		metaTags: d.metaTags, extractedContent: d.variables, highlights, selection: selection || '',
	} as any);
	const ar = createAsyncResolver(doc as any), sp = createSelectorProcessor(doc as any);
	const errs: string[] = [];
	const origErr = console.error; console.error = (...a: any[]) => { errs.push(a.map(String).join(' ')); };
	const compile = (t: string) => compileTemplate(0, t, variables, url, ar, sp);
	const matched = matchTemplate([template], url, d.schemaOrgData);
	const [props, name, content] = await Promise.all([
		Promise.all(template.properties.map(async (p: any) => ({ name: p.name, type: p.type, value: formatPropertyValue(await compile(p.value.replace(/\\"/g, '"').replace(/\\n/g, '\n')), p.type, p.value) }))),
		compile(template.noteNameFormat), compile(template.noteContentFormat)]);
	console.error = origErr;
	const typeMap: Record<string, string> = {}; for (const p of template.properties) typeMap[p.name] = p.type;
	console.log(`TRIGGER: ${matched ? 'yes' : 'NO'}\nNAME: ${sanitizeFileName(name)}\n` + generateFrontmatter(props as any, typeMap) + content);
	const real = errs.filter(e => !/Error parsing JSON in first filter/.test(e));
	if (real.length) console.log('\n!! ERRORS:\n' + [...new Set(real)].join('\n'));
}
main();
