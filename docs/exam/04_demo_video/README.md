# AION demo video

`../FINAL/6_AION_Demo_Video.mp4` (about 5 min, 1440×900) is a screen recording of the real AION dashboard, driven by Playwright. Every click is a real action on the running system. Captions explain each step, and waiting periods are shown in fast-forward.

The video covers:
- sign-in and roles;
- choosing the AI provider;
- notifications;
- detection of a real production error and the customer's view of it;
- the evidence-grounded root cause, from Claude acting as the MCP-connected agent;
- logs, Git correlation and the evidence pack with redaction;
- the AI-written fix and the 5-step validation;
- the two-person approval, including a viewer who cannot approve;
- deployment, verification and production after the fix;
- the audit trail and one-click rollback;
- Insights and notification deliveries.

GitHub pull requests with the Actions CI gate, and the Docker sandbox, are supported but not enabled in this recording.

## How it was made

| File | Purpose |
|---|---|
| `record.js` | Playwright script: captions, cursor, all scenes; starts `demo/run_demo.py --fresh` |
| `answerer.py` + `answers.py` | The AI agent's answers (root cause and fix), submitted through AION's agent API, the same calls the MCP tools make |
| `receiver.py` | Local webhook that receives the notifications |
| `post.py` | Speeds up the waiting periods and encodes the MP4 (ffmpeg) |

To re-record:
1. Use a fresh `workspace/` and a `backend/.env` with the service token, agent token, secret key and `AION_REQUIRED_APPROVALS=2`.
2. Create the users `aditya` (admin), `harshal` (approver) and `malhar` (viewer) with the demo password used in `record.js`.
3. Start `python -m aion`, `receiver.py` and `answerer.py answers.py`.
4. Run `node record.js`, then `python post.py ff.json out.mp4`.
