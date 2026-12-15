// Export design tokens from src/app.css to design-tokens.json (W3C DTCG).
//
// app.css is the source of truth; this script parses its :root and
// [data-theme] blocks so the JSON can never drift from the CSS.
// Run: npm run tokens:export
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.dirname(fileURLToPath(import.meta.url));
const cssPath = path.join(root, '..', 'src', 'app.css');
const outPath = path.join(root, '..', 'design-tokens.json');

const css = readFileSync(cssPath, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');

function blockVars(selector) {
  const start = css.indexOf(selector);
  if (start === -1) throw new Error(`selector not found: ${selector}`);
  const open = css.indexOf('{', start);
  let depth = 0;
  let end = open;
  for (let i = open; i < css.length; i++) {
    if (css[i] === '{') depth++;
    else if (css[i] === '}' && --depth === 0) {
      end = i;
      break;
    }
  }
  const body = css.slice(open + 1, end);
  const vars = new Map();
  for (const m of body.matchAll(/--([\w-]+)\s*:\s*([^;]+);/g)) {
    vars.set(m[1], m[2].trim());
  }
  return vars;
}

// var(--x) -> DTCG alias {group.path}, routed by prefix
function aliasFor(name) {
  const routes = [
    ['pal-', 'color'],
    ['space-', 'spacing'],
    ['text-', 'fontSize'],
    ['leading-', 'lineHeight'],
    ['shadow-', 'boxShadow'],
    ['radius-', 'borderRadius'],
    ['transition-', 'transition'],
    ['font-', 'fontFamily'],
  ];
  for (const [prefix, group] of routes) {
    if (name.startsWith(prefix)) return `{${group}.${name.slice(prefix.length)}}`;
  }
  return `{semantic.light.${name}}`;
}

function inferType(value) {
  if (/^#[\da-f]{3,8}$/i.test(value) || /^rgba?\(/.test(value)) return 'color';
  if (/^-?[\d.]+(px|rem|em|vw|vh|%)$/.test(value)) return 'dimension';
  if (/^-?[\d.]+$/.test(value)) return 'number';
  return 'string';
}

function aliasType(name) {
  if (name.startsWith('space-') || name.startsWith('radius-') || name.startsWith('text-')) return 'dimension';
  if (name.startsWith('leading-')) return 'number';
  if (name.startsWith('shadow-')) return 'shadow';
  if (name.startsWith('transition-')) return 'duration';
  if (name.startsWith('font-')) return 'fontFamily';
  return 'color'; // pal-* primitives and all semantic theme vars are colors
}

function token(value, type) {
  const varMatch = value.match(/^var\(--([\w-]+)\)$/);
  if (varMatch) return { $value: aliasFor(varMatch[1]), $type: type ?? aliasType(varMatch[1]) };
  return { $value: value, $type: type ?? inferType(value) };
}

const rootVars = blockVars(':root {');
const darkVars = blockVars('[data-theme="dark"]');
const lightVars = blockVars('[data-theme="light"]');

const out = {
  $description:
    'InkWell design tokens, generated from src/app.css by scripts/export-design-tokens.mjs — do not edit by hand. Semantic values are the light theme; dark overrides live under semantic.dark.',
  color: {},
  spacing: {},
  fontSize: {},
  fontFamily: {},
  lineHeight: {},
  boxShadow: {},
  borderRadius: {},
  transition: {},
  alias: {},
  semantic: { light: {}, dark: {} },
  component: { button: {}, input: {}, card: {}, badge: {}, dialog: {}, message: {}, focus: {} },
};

const componentPrefixes = [
  ['button-', 'button'],
  ['input-', 'input'],
  ['card-', 'card'],
  ['badge-', 'badge'],
  ['dialog-', 'dialog'],
  ['message-', 'message'],
  ['focus-', 'focus'],
];

for (const [name, value] of rootVars) {
  if (name.startsWith('pal-')) {
    out.color[name.slice(4)] = token(value, 'color');
  } else if (name.startsWith('space-')) {
    out.spacing[name.slice(6)] = token(value, 'dimension');
  } else if (name.startsWith('text-')) {
    out.fontSize[name.slice(5)] = token(value, 'dimension');
  } else if (name.startsWith('leading-')) {
    out.lineHeight[name.slice(8)] = token(value, 'number');
  } else if (name.startsWith('shadow-')) {
    out.boxShadow[name.slice(7)] = token(value, 'shadow');
  } else if (name.startsWith('radius-')) {
    out.borderRadius[name.slice(7)] = token(value, 'dimension');
  } else if (name.startsWith('transition-')) {
    out.transition[name.slice(11)] = token(value, 'duration');
  } else if (name.startsWith('font-')) {
    out.fontFamily[name.slice(5)] = token(value, 'fontFamily');
  } else {
    const comp = componentPrefixes.find(([p]) => name.startsWith(p));
    if (comp) {
      out.component[comp[1]][name.slice(comp[0].length)] = token(value);
    } else {
      out.alias[name] = token(value, 'color');
    }
  }
}

for (const [name, value] of darkVars) out.semantic.dark[name] = token(value, 'color');
for (const [name, value] of lightVars) out.semantic.light[name] = token(value, 'color');

// Drop undefined $type keys produced for alias references.
JSON.stringify(out, null, 2); // sanity: serializable
function prune(node) {
  if (Array.isArray(node)) return node.map(prune);
  if (node && typeof node === 'object') {
    return Object.fromEntries(
      Object.entries(node)
        .filter(([, v]) => v !== undefined)
        .map(([k, v]) => [k, prune(v)])
    );
  }
  return node;
}

writeFileSync(outPath, JSON.stringify(prune(out), null, 2) + '\n');
console.log(
  `Wrote ${outPath}: ${rootVars.size} root vars, ${lightVars.size} light, ${darkVars.size} dark`
);
