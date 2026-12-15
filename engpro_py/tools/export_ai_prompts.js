// Trích nguyên văn câu lệnh (prompt), schema và bảng tĩnh của trợ lý AI từ server.js ra app/data/ai_prompts.json,
// để bản Python dùng đúng nội dung của bản Node. Chạy lại khi sửa prompt ở server.js:
//   node engpro_py/tools/export_ai_prompts.js
const fs = require('fs');
const path = require('path');
const ROOT = path.join(__dirname, '..', '..');
const lines = fs.readFileSync(path.join(ROOT, 'server.js'), 'utf8').split('\n');
const NAMES = ['AI_FEATURE_LABELS', 'AI_DAILY_LIMITS', 'AI_LANGUAGES', 'AI_LANGUAGE_FEATURES', 'TFNG_WORDS', 'EXPLAIN_SYSTEM', 'EXPLAIN_SCHEMA',
  'INSIGHTS_SYSTEM', 'INSIGHTS_SCHEMA', 'ASK_SYSTEM', 'ASK_SCHEMA', 'ASK_ANSWER_PATTERNS', 'ASK_DO_WORK_PATTERNS', 'ASK_GUARD_FALLBACK',
  'WRITING_TASKS', 'WRITING_SYSTEM', 'WEB_CHECK_SCHEMA', 'GENERATE_SYSTEM', 'GENERATE_SCHEMA', 'GENERATE_LEVELS'];
const out = {};
for (const name of NAMES) {
  const start = lines.findIndex(l => l.startsWith(`const ${name} =`));
  if (start < 0) throw new Error('Không thấy ' + name);
  let value, done = false;
  for (let end = start; end < start + 200 && !done; end++) {
    const code = lines.slice(start, end + 1).join('\n');
    try { value = new Function(code + `\nreturn ${name};`)(); done = true; } catch (e) { if (!(e instanceof SyntaxError)) throw e; }
  }
  if (!done) throw new Error('Không đọc được ' + name);
  out[name] = JSON.parse(JSON.stringify(value, (k, v) => (v instanceof RegExp ? { $regex: v.source, flags: v.flags } : v)));
}
fs.writeFileSync(path.join(__dirname, '..', 'app', 'data', 'ai_prompts.json'), JSON.stringify(out, null, 1) + '\n');
console.log('Đã ghi', Object.keys(out).length, 'hằng số');
