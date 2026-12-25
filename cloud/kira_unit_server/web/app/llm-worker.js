import { WebWorkerMLCEngineHandler } from '/vendor/web-llm/index.js';

const handler = new WebWorkerMLCEngineHandler();
onmessage = (event) => handler.onmessage(event);
