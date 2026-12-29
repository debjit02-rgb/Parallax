// Optional CPU inference worker. Only receives a prompt and schema on stdin.
import {getLlama, LlamaChatSession} from 'node-llama-cpp';
let data = '';
for await (const chunk of process.stdin) data += chunk;
const {prompt, shape} = JSON.parse(data);
const llama = await getLlama({gpu:false, build:'never'});
try {
  const model = await llama.loadModel({modelPath:process.argv[2]});
  const context = await model.createContext({contextSize:6144, threads:2});
  const grammar = await llama.createGrammarForJsonSchema(shape);
  const session = new LlamaChatSession({contextSequence:context.getSequence()});
  const text = await session.prompt(prompt + '\n/no_think', {
    grammar, temperature:0.1, maxTokens:480, budgets:{thoughtTokens:0}
  });
  console.log('RESPONSE=' + JSON.stringify(grammar.parse(text)));
} finally {
  await llama.dispose();
}
