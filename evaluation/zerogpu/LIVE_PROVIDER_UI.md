# TrustCheck live provider UI tests · 13 December 2026

Chrome used the Vercel-mode build served on loopback with real Supabase guest sessions and the FastAPI routes. The test enabled Gemini, Tavily and Groq. It excluded GNews to isolate the article path. The temporary server was stopped after testing. No cloud deployment was involved.

## YouTube review

Each public URL returned a summary. Clicking the first proposed claim in each case populated the claim verifier with matching text. No GPU inference was used. The tests check integration and basic relevance, not factual accuracy of the generated claims.

| Video | Suggested claims | Summary topic |
| --- | ---: | --- |
| [Google demo](https://www.youtube.com/watch?v=9hE5-98ZeCg) | 3 | Multimodal Live API |
| [Me at the zoo](https://youtu.be/jNQXAC9IVRw) | 1 | Elephants and their trunks |
| [Neural network introduction](https://www.youtube.com/watch?v=aircAruvnKk) | 2 | Recognizing a handwritten 3 |

## Earlier claim checks before optimization

Each non-ambiguous run returned five source links. All four runs fell back to a summary without inline answer citations. Counts refer to sources with at least one assessed section.

| Input | Assessed | Result |
| --- | ---: | --- |
| Apollo 11 landed on the Moon in July 1969. | 4/5 | Evidence supports |
| India’s Chandrayaan-3 landed on Mars in August 2023. | 0/5 | Insufficient evidence |
| Same claim after waiting | 2/5 | Insufficient evidence |
| According to ISRO, Chandrayaan-3 landed on Mars on 23 August 2023. | 2/5 | Evidence contradicts |
| Virat hit a century | No search | Asked for match or date |

Groq reported HTTP 429 at 8,000 tokens per minute and HTTP 413 for a 9,446-token request.

## Follow-up after batching

The local Vercel-mode UI used live Supabase guest authentication, Tavily and Groq. GNews was disabled in the temporary test server to isolate the Tavily path. No private credentials were added to the source. The first batching implementation sometimes returned just one assessment. The final version requires a structured result for each submitted source with the configured GPT-OSS model.

| Chrome test | Observed result |
| --- | --- |
| Apollo 11 landing in July 1969 | Supported, five assessed, three and four citations on separate runs |
| Chandrayaan-3 Mars landing in August 2023 | Contradicted, five assessed, four citations |
| Same Mars claim with ISRO and the exact date | Contradicted, five assessed, four citations |
| Chandrayaan-3 landing made India the first country ever to land on the Moon | Insufficient evidence on one run. Contradicted with two citations on repeat. Both assessed five sources. |
| Virat hit a century | Asked for event context without search |

The final three-claim run used 2,609, 3,262 and 3,105 tokens across all Groq calls for each claim respectively. Checks were sequential with nine seconds between completed requests and the next input. The repeated misleading claim used 3,096 tokens. No 413 or 429 appeared in these runs. The observed token counts are not guaranteed ceilings. Shared quotas, changing source quality and concurrency can affect results. Some citations came from social media. Matching a source quote does not establish publisher reliability.

## Guest and credential checks

Two separate live guest identities were used. The owner created and read a temporary case. An unsigned visitor was redirected to sign-in, and the other guest received no row and saw Case Not Found at the direct URL. The owner removed the test case. This did not exercise every storage policy.

Gitleaks found no matches in the current candidate tree. Private environment values were absent from both checked browser bundles. History still includes old GNews and Serper secrets. Revoke exposed credentials, rotate the Gemini and Tavily keys shared in chat and verify email confirmation settings before public access.
