// Only trusted model weights and JSON data enter this process.
import {getLlama, LlamaChatSession} from 'node-llama-cpp';
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {prompt, shape} = JSON.parse(input);
const compact = process.env.GGUF_COMPACT === 'yes';
const contextSize = compact ? 2048 : 6144;
const maxTokens = compact ? 210 : 480;
let stage = 'load', llama;
try {
  llama = await getLlama({gpu:false, build:'never'});
  const model = await llama.loadModel({modelPath:process.argv[2]});
  stage = 'context';
  const context = await model.createContext({contextSize, threads:compact?1:2});
  const tokens = model.tokenize(prompt);
  const limit = context.contextSize - maxTokens - 160;
  if (limit < 256) { stage = 'capacity'; throw Error(); }
  // Preserve instructions and final source/feedback, reserving tokens for JSON.
  const head = Math.floor(limit * .35);
  const text = tokens.length <= limit ? prompt :
    model.detokenize(tokens.slice(0,head)) + '\n[context shortened]\n' +
    model.detokenize(tokens.slice(head-limit));
  stage = 'grammar';
  const grammar = await llama.createGrammarForJsonSchema(shape);
  const session = new LlamaChatSession({contextSequence:context.getSequence()});
  stage = 'decode';
  const raw = await session.prompt(text + '\n/no_think', {
    grammar, temperature:0, maxTokens, budgets:{thoughtTokens:0}
  });
  stage = 'parse';
  const data = grammar.parse(raw);
  console.log('RESPONSE=' + JSON.stringify({data,rss_kib:process.resourceUsage().maxRSS,
    context:context.contextSize,input_tokens:tokens.length}));
} catch {
  console.error('PX_STAGE=' + stage);
  process.exitCode=1;
} finally {
  await llama?.dispose();
}
