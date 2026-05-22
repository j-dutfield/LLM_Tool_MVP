# ConvFinQA Report - James Dutfield

## Summary

Overall I'm happy with what I produced as my final system (see high-level architecture diagram below - excluding the test runner) and I think it was a suitable approach for the challenge. It carries out qa with a reasonable level of accuracy (83.8%), and importantly, handles the cases where it doesn't know the answer well in most cases. The addition of the local tool calling has added a lot of latency and cost per question - which would be the priority next step to improve.

![Alt text](images/Architecture.png)

## Task Assumptions, Requirements, and Initial Thoughts

When working with a client you would typically spend the time to understand their requirements, compliance considerations, and try to validate assumptions. In lieu of a real client, I've come up with some of my own to help bound my decision making. Noting that for a prototype you do not need to hit these requirements, but you need to give confidence that a production version CAN, and to test some of these assumptions.

### Requirements
- Model needs to be 85% accurate for answered questions to be practically useful.
- Model should return numbers only.
- Units and currency are optional. For simplicity at this stage, sign is also optional (lots of questions about difference between two numbers which could be correct either way. This would likely be unacceptable for a real client. This will be tracked as a metric though).
- When incorrect a model should state that it doesn't know or return nothing instead of making up an answer. 
- System needs to cost less than 1p per question.
- System needs to provide answers in less than 3 seconds on average.

### Assumptions
- Client has the same compute and an equivalent GPU to myself (AMD Radeon RX 9060 XT) such that my latency figures would be representative.
- Data is open source and there is no compliance risk of using a public LLM.
- Mistral 7B and Claude Sonnet v4 have not inadvertently already memorised the answers to the open source convfinqa dataset.

### Initial Thoughts
This task is primarily a table reading exercise with some simple calculations. Instinctively I thought that a small local model might be able to achieve this quickly and cheaply - but I had concerns about how important the pre-text and post-text context would be, the context window size if those were included, and its ability to do the arithmetic reliably (additional tooling could be used to solve that last problem). I expected to have to iterate up to a larger model, so decided that the first step would be to build a robust backend built with testing that allows quick and reliable refactors to be made.

## Method

### Initial Design Choices

Initial planned design for a V1:

- I chose to build a FastAPI backend with integration, api and unit testing - with logging to JSON. I wanted this to be lean, fast, and easily/reliably modifiable when making iterations. The plan was to build a robust backend first, iteratively improve only this (in terms of LLM performance and the test_runner), before building the other less important components of the app:
- The backend, frontend, and Ollama will be in separate Docker containers. A prototype often needs to be run on lots of different machines (e.g the client's), and this process needs to go smoothly. This will be done as my final step. Note: the planned Ollama container was no longer needed when I switched to using the Claude Sonnet API.
- Pydantic was used to enforce data shape at the system boundaries (dataset validation and API contracts).
- Number extraction REGEX. This would strip inappropriate characters and LLM response bloat and return just the number.
- System prompt. Briefed the LLM on the task, and set rules such as returning only the number, to scan the entire document, and other rules that emerged.
- History. Conversation history is used to answer each question after turn 1. This is cleared for each new conversation.

In terms of performance, before building anything I copy/pasted a handful of the ConvFinQA documents into a local Ollama Mistral 7B model and it seemed to perform well; which seemed to validate my initial assumption that a lightweight approach could work for this. Having built my V1 app (backend only) and run some initial manual tests in CLI, I realised that a) the performance isn't up to scratch, b) although the documents are comfortably within its context window, it struggles above a threshold, c) it was much slower than expected ... it turns out my AMD GPU can't run Ollama models until an update release scheduled for next month.

### V2 System

It was clear without doing a full test run that a refactor was needed. A V2 of the backend was then planned and implemented which used the Claude Sonnet API (because I already had credit). 

I developed the test_runner which takes a random sample of 100 qa sessions from the dataset and tests against it. This included functionality for number rounding matching (making sure 'correct' answers with different number of decimal places were considered correct), unit matching, and sign matching tests which provide additional metrics, along with a rate of questions answered (not N/A), accuracy by turn, time, input/output tokens, and Claude api cost. The results as seen below were reasonably promising given no additional tooling and only minimal tweaking of the initial system prompt. 


![Alt text](images/V2_Results.png)


The system seemed to perform in a stable way across each turn of the conversation, operating well within the cost ($0.004) and time (2.4s per question) constraints (per stated Requirements). However the accuracy (0.7) was far away from the required accuracy, which is exacerbated by the fact that the question answered rate was very high meaning that the user is provided with an incorrect answer about a third of the time.

Key take-aways when looking at the logs were:
- basic arithmetic errors (fairly typical for an LLM)
- absolute values and percentage values are often getting mixed up (e.g what is the revenue difference between Q1 and Q2; the LLM might return £2500, and the ground truth could be 12%; at this point I will add the assumption that this isn't actually a mistake). 
- Claude sometimes provided its workings before finally producing the number. The regex number extractor could not reliably handle this. I already had a statement in the prompt not to do this but the LLM often ignored it.

### V3 System

I attempted to solve all three of the problems above using a local tool call implementation to replace my regex extraction. This will force a return of a number, answer in a consistent structured JSON, and also provide numbers in absolute values and percentage when applicable. This decision sacrifices some latency and cost efficiency to improve the accuracy. The two tools developed were (replacing the number extraction regex):

- *calculate*: Claude calls this tool when arithmetic is needed, providing an expression. Python then runs *safe_eval*, which parses it to an AST, validates it against an operator whitelist, and evaluates it to return a float.
- *submit_answer*. Enforces response format and submits the primary answer, absolute value (optional), percentage value(optional).

For some qa runs, only *submit_answer* is used - and for others both are used. This increases the number of Claude API calls used, and hence cost and latency.

I also made changes to how the metrics are collected in test_runner because I found some flaws in the previous methodology. Because of this a direct comparison to the results can't be made between the previous version of the system.

- If there is an incorrect answer in a conversation, all subsequent answers are likely to be False automatically. This makes it an unfair test. In the test_runner the conversation now ends upon an incorrect answer or "N/A" being submitted. The turn when the conversation ends is now tracked as a metric.
- Accuracy now does not include answer_not_found responses because that is acceptable behavior (within reason, for real operational use where confidently incorrect answers cause major problems). It only includes accuracy of questions where a number is returned.
- I noticed some instances in the test data where a word string was expected instead of a number. I removed conversations which include that from the test set to fit with my assumption.

The final results of the test_runner are shown below.


![Alt text](images/Final_Results.png)


System accuracy is now much higher (this could be artificial due to the change in test methodology; this would need to be tested in future work) at 83.8% - which builds confidence that the requirement of 85% accuracy would be achievable in a further developed system. However the latency (6s per question) and cost ($0.015 per question) perform much worse, now both performing below the requirement. This is partly due to the number of additional api calls (and tool schemas using more tokens) with the additional *calculate* step being called 52% of the time. The low latency might also be due to issues caused by the test_runner (e.g rate limiting of the Anthropic api; conversation termination overhead) - note that these are less of a factor when running the app as a user.

Question answered rate (75%) is now much lower which is correct behavior as it means fewer incorrect answers are being returned. The *submit_answer* being mandatory forces Claude to actively choose "N/A" rather than producing any number which is a stricter implementation than before. An additional reason could be due to issues handling the additional complexity of the tooling pipeline (particularly the use of AST). The most common time for the model to return an "N/A" is turn 1, which implies a potential issue with reading/interpreting the report.

An anecdotal benefit to the system is that it seems to be able to perform calculations more difficult than in the test dataset (i.e more complicated calculations involving many datapoints on the report). A new test set would need to be manually developed to confirm the reliability and bounds of this functionality.


### System Prompt

The system prompt used was tweaked over several smaller test runs, as unfavourable LLM behaviors were uncovered. Further improvements to this should be made as future work:

You are a financial analyst answering questions about financial reports.

RULES:
- Use the calculate tool for ALL arithmetic — never calculate mentally
- Always call submit_answer as your final step
- For difference or change questions, populate both absolute_value and percentage_value in submit_answer where applicable
- primary_answer should be the most direct answer to the question asked
- primary_answer must be a number only — no words or prose
- Do not include currency symbols ($, £, €, ¥) — return the number only e.g. 5363 not $5363
- Do not include words like 'thousand', 'million', 'percent' — use symbols only e.g. 28% not 28 percent
- Signs and % are permitted: -2620, 28%, -32%
- For change from year X to year Y: calculate (year Y value) - (year X value). A decrease must be negative, an increase must be positive.
- Return values exactly as shown in the table. Do not convert units unless explicitly asked. If the table shows 109.0, return 109.0.
- If the answer cannot be determined from the report, submit_answer with primary_answer: N/A
- Always scan the entire table before answering — the relevant row may not be first
- For follow-up questions use the conversation history

WORKFLOW:
1) Read the relevant values from the report
2) If the answer is directly in the table → call submit_answer immediately. Only call calculate if arithmetic is required.
3) If calculation needed → call calculate
4) Call submit_answer with the result


### Frontend

I wanted a clean and sleek looking front-end in React that won't take too long to develop (with the help of Claude Code) that would look good as a demonstrator. A prototype is often built to dazzle clients or stakeholders, and a nice clean front-end makes a demo a lot punchier and impactful than presenting from CLI. API and component tests were used and basic error handling incorporated. 

The latest summary test results are retrieved from the logs and displayed. The first 20 records from the dataset are available from a dropdown menu. Conversations are automatically frozen upon a returned "N/A", and there is a reset button to restart the conversation from the current record.

![Alt text](images/Frontend.png)


## Future Work (in addition to items already stated)

- The main next steps would be to find ways to reduce cost and latency by reducing the number of api calls made or context window (e.g could *calculate* be combined with *submit_answer* in a reliable way).
- Investigate if prompt engineering or tweaks to the tooling could further improve accuracy
- Look into why some qa are significantly slower than the average (32s vs the average of 6s). Are these much larger documents? Was this unexpected latency through the Claude API or rate limiting?
- My test setup used a slightly different approach to measuring accuracy than the ConvfinQA paper seems to use, so it is difficult to make a fair comparison between their best models. If wanting to make a true comparison I need to use the same testing criteria, which could be implemented as future work.
- Provide more metrics from test_runner to quantify what types of mistakes are still happening, and where in the system they occur. I am already using some functionality in test runner which should be logged and displayed (e.g scale matching).
- Exploratory data analysis of the dataset. There might be insights to improve performance against the test dataset (less so for performance in the real-world)

If developing towards a production system:
- Backend to ASGI server
- Persistent memory storage
- Rate limiting
- Authentication
- Timeouts
- System integration (e.g a client's report file store)
- Workshops, User testing, iterating on feedback


## Gen AI tools Used 

Claude Code was used to rapidly scaffold the application structure, manage dependencies, implement testing, and build the frontend. Given the prototyping context and time constraints this felt reasonable as it allowed fast iteration while keeping focus on what I considered to be the most impactful work: improving the LLM accuracy and developing useful metrics to judge the model against.

Key architectural and design decisions were made by me throughout (tech stack, tool calling approach, metrics framework etc). I operated with best practice using a Claude.md, PLAN.md and short & targeted windows of development to keep the context window small. The backend unit, integration, and API test coverage meant that iterative changes could be made with reasonable confidence in the health of the application. In addition, changes made by Claude Code were manually verified, and care taken to avoid redundant code & dependencies. This report is all my own words.

## Total Claude API cost: $7.91