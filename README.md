# AI App Deployer — Enterprise GenAI Chatbot on AWS

A serverless, real-time GenAI chatbot built on **AWS Bedrock**, using a WebSocket-based
architecture for streaming-style chat over API Gateway, backed by Lambda, DynamoDB,
SQS (FIFO), S3, Cognito, and CloudFront.

## Architecture

```
Client (Streamlit / static frontend on S3 + CloudFront)
   │
   ├── Auth: Cognito token → CustomAuthorizer (validates via cognito-idp get_user)
   │
   ├── WebSocket $connect    → connection-handler     → writes connectionId to DynamoDB
   ├── WebSocket $disconnect → disconnect-handler      → removes connectionId from DynamoDB
   ├── WebSocket $default    → default-handler         → validates 'sendMessage' action,
   │                                                       pushes message to SQS FIFO queue
   │
   ├── SQS FIFO Queue → triggers genai-app-processor
   │        → invokes Amazon Bedrock (Nova Lite, via APAC inference profile, ap-south-1)
   │        → posts response back to the client via API Gateway Management API
   │        → cleans up stale connections (GoneException / BadRequestException) from DynamoDB
   │
   └── REST POST /feedback → feedback → stores feedback JSON in S3 (with CORS headers)
```

## Components

| Lambda | Trigger | Purpose |
|---|---|---|
| `custom-authorizer` | API Gateway custom authorizer | Validates Cognito access token, allows/denies WebSocket connection |
| `connection-handler` | WebSocket `$connect` | Stores new connection ID in DynamoDB (`GenAIAppConnections`) |
| `disconnect-handler` | WebSocket `$disconnect` | Removes connection ID from DynamoDB |
| `default-handler` | WebSocket `$default` | Validates incoming action, queues message to SQS FIFO |
| `genai-app-processor` (AWS Lambda name: **GenAIAppProcessor**) | SQS (FIFO queue) | Invokes Bedrock model, streams the answer back over the WebSocket connection |
| `feedback` | REST API (`POST /feedback`) | Persists user feedback (rating + message) as JSON in S3 |

## AWS Services Used

- **API Gateway** — REST API (feedback endpoint) + WebSocket API (chat)
- **Lambda** — all backend logic (see table above)
- **Amazon Bedrock** — Nova Lite (APAC inference profile) for chat responses
- **DynamoDB** — `GenAIAppConnections` table (tracks live WebSocket connections)
- **SQS (FIFO)** — decouples message ingestion from Bedrock invocation, keeps per-connection ordering via `MessageGroupId`
- **S3** — static frontend hosting + feedback storage bucket
- **CloudFront** — CDN in front of the S3 frontend
- **Cognito** — user authentication (access tokens validated by the custom authorizer)

## Environment Variables

| Lambda | Variable | Description |
|---|---|---|
| `default-handler` | `SQS_QUEUE_URL` | URL of the FIFO queue that buffers incoming chat messages |
| `genai-app-processor` | `WEBSOCKET_DOMAIN` | API Gateway WebSocket domain, used to post responses back to clients |
| `genai-app-processor` | `WEBSOCKET_STAGE` | Deployment stage of the WebSocket API |

## Notes

- The `genai-app-processor` folder corresponds to the **`GenAIAppProcessor`** Lambda function
  in AWS (folder is kebab-case here for repo readability; the console name is PascalCase,
  consistent with the other functions: `GenAIApp-CustomAuthorizer`, `GenAIApp-Connection-handler`,
  `GenAIAPP-DisconnectHandler`, `GenAIAPP-DefaultHandler`, `GenAIAppProcessor`, `GenAIApp-Feedback`).
- The Bedrock model in use is **Nova Lite** (`apac.amazon.nova-lite-v1:0` inference profile,
  `ap-south-1`) — not Nova Pro.
- The SQS queue is **FIFO**, using the WebSocket `connectionId` as the `MessageGroupId` so
  that messages from the same client are processed in order.
- Stale WebSocket connections (client disconnected without a clean `$disconnect` event) are
  detected in `genai-app-processor` via `GoneException` / `BadRequestException` and cleaned
  up from DynamoDB automatically.

## Repo Structure

```
.
├── README.md
├── .gitignore
└── lambdas/
    ├── custom-authorizer/lambda_function.py
    ├── connection-handler/lambda_function.py
    ├── disconnect-handler/lambda_function.py
    ├── default-handler/lambda_function.py
    ├── genai-app-processor/lambda_function.py
    └── feedback/lambda_function.py
```
