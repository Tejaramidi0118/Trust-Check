# TrustCheck local UI verification · 13 December 2026

[Open the local workspace](http://127.0.0.1:8108/upload). The website remains undeployed. No changes were made to the published model service during this round.

## Latest checks

| UI path | Actual service or fixture | Result |
|---|---|---|
| Optional Hugging Face login | Actual local guest, public OAuth client and free personal account in Zen | Connected, checked a video, then disconnected and returned to guest mode |
| AI video | Live ZeroGPU via the local UI, Sora0.mp4 | Strong AI-generation signals, 16 of 16 frames flagged |
| Repeat video | Same tab, same bytes | Cache reuse indicated. Automated replay also verified no second upload |
| Instagram | Three real links from the project folder, local WebGPU | 15/16 flagged, inaccessible, 0/16 flagged, in file order |
| YouTube and X | Real public test links, local WebGPU | 0/16 flagged on each |
| Two guests | Two live Supabase anonymous sessions in separate Chrome contexts with simulated queue responses | Each submitted once for the same file. Repeats reused only that guest's result. A simulated quota error affected one browser only. Both sessions signed out |
| OAuth error paths | Simulated authorization and plan responses | Declined consent, paid plan and plan change handled. No uploads on failed plan checks. PKCE challenge verified |
| Fallback and mobile | Recorded responses and simulated saved storage | Invalid response, cancellation during upload, mobile layout, link, saved image and video checks passed |

The second reel returned an empty response to the public Instagram extractor. The UI offered file upload and produced no prediction. These link checks establish retrieval and execution only. The tests did not measure concurrent live GPU throughput or compare every social clip with known ground truth.

## Cost and privacy controls

Guest checks use the anonymous ZeroGPU pool. Optional sign-in uses the local public client with openid and profile scopes. The callback is registered for 127.0.0.1 only. Use the local URL above. Connected checks verify the free personal plan before sending uncached files. Credentials stay in memory for at most one hour. Disconnect clears the in-app session. To revoke the separate consent grant use Hugging Face account settings.

Cached cloud results are keyed by the SHA-256 digest of file bytes and media type. Up to 32 successful results can be reused in the same tab for 30 minutes. Changing TrustCheck identity or refreshing clears them. Files are not retained in the prediction cache. Quota errors include a retry time when supplied by the provider. Otherwise a one-minute local backoff discourages repeated attempts without predicting the actual reset. No automatic paid retry, shared operator token or automatic local model download is used.

The existing Space keeps its 10 and 30 second maximum GPU requests. End-to-end elapsed time includes uploads and waiting and does not establish safe lower GPU timeouts. The optimization here avoids unnecessary submissions. Exact remaining GPU seconds and billing ledger were not measured.

## Additional checks

Run in the existing evaluation setup. The real-guests flag creates two temporary guest sessions. Social mode fetches public links and uses the local WebGPU model.

```sh
node evaluation/zerogpu/identity.cjs
node evaluation/zerogpu/guests.cjs --real-guests
node evaluation/zerogpu/ui-test.cjs social
```

## Earlier anonymous-only build

### How to check a file

Choose a file in Image detection or Video & link verification. Select Free ZeroGPU or Local, then press Check. A saved file can also be checked in Screening details. Selecting a file, previewing it or saving a case does not invoke ZeroGPU. Results are temporary.

- Free ZeroGPU sends the media directly from the browser to the [public pilot](https://huggingface.co/spaces/TejaRamidi/trustcheck-screening-pilot). Use non-sensitive files. The service can temporarily cache uploads. Generic upload names do not remove embedded metadata. Cancellation cannot recall a file already transferred.
- The client uses anonymous requests with no Hugging Face token, paid inference provider, automatic fallback or local model download. Free capacity may run out. Choosing Local is a separate action.
- Local uses the existing Frontier backend or browser WebGPU video check. The latter downloads approximately 634 MB on first use. Links still depend on the existing retrieval rules. A linked clip is sent to the pilot only when the user requests a cloud check.
- Frame percentages are sample counts, never a probability of authenticity. The hosted endpoint returns no quarter scores. Those controls remain available for local checks only.

### Chrome results

| Input | UI outcome | Elapsed |
|---|---|---:|
| ForenRoute real photo | Likely real | 6.35 s |
| ForenRoute AI image | Likely AI | 2.33 s |
| MSVD real clip | No strong AI-generation signals, 0/16 | 5.41 s |
| Sora clip | ZeroGPU quota message, no result | 3.33 s |

The live run used an actual guest session and public benchmark files. No further GPU submissions were made after the quota response. These timings include network and queue delays. They do not measure general detection accuracy. The Sora clip had previously produced 16/16 flags through the [live API](LIVE.md).

With simulated storage and recorded or constructed responses, Chrome exercised the 100% video result at 390 px width, saved-file retrieval for both media types, an MP4 link, insecure link rejection, malformed result rejection, clearing stale results, cancellation and invalid video rejection. Cancellation was tested during upload after adding request abort handling. These tests used the live public API metadata but no inference. Social platforms and actual saved user media were not exercised.

Both local modes passed in Chrome with a test guest session. Frontier classified the real image as likely real. GPTTrace flagged 16/16 Sora frames. Neither local run contacted Hugging Face. Production build, application TypeScript check, lint of changed UI files, existing video rule tests and a scan for private environment credentials in dist passed. Vite still warns about large existing chunks.

### Reproduction

Use Node 24, Chrome, playwright-core on the module path and the cached benchmark fixtures. Start the local server on port 8108 with both legacy local modes available. Run from the project root. The last command creates a guest session and consumes free Space quota.

```sh
node evaluation/zerogpu/ui-test.cjs replay
node evaluation/zerogpu/ui-test.cjs local
node evaluation/zerogpu/ui-test.cjs guest img0 img1 MSVD0 Sora0
```
