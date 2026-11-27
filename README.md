# CampusConnect

**One Campus. Every Event. One Platform.**

CampusConnect is a centralized, serverless campus event management platform built for the **Techfest IIT Bombay × AWS ShipIt Challenge 2026**.

## Problem Statement
College events are often managed across disconnected Google Forms, spreadsheets, WhatsApp groups, and paper attendance registers—leading to duplicate registrations, overbooking, manual check-in bottlenecks, and zero centralized analytics.

## Features
- **Authentication & RBAC:** Amazon Cognito Hosted UI (OAuth2 Authorization Code Flow + PKCE) with `STUDENT`, `ORGANIZER`, and `ADMIN` groups.
- **Event Discovery & Management:** Search, category filtering, S3 presigned poster uploads, capacity/deadline enforcement, and lifecycle statuses (`DRAFT`, `PUBLISHED`, `CANCELLED`, `COMPLETED`).
- **Atomic Registration & Digital QR Tickets:** DynamoDB `TransactWriteItems` prevents overbooking and duplicate registrations; `secrets.token_urlsafe(32)` generates opaque QR passes (zero PII in QR payloads) rendered with `qrcode.js`.
- **Real-Time QR Attendance Scanner:** `html5-qrcode` camera scanner with manual fallback, atomic conditional check-in, and duplicate-scan rejection.
- **Analytics & CSV Export:** Live `Chart.js` dashboards for organizers and administrators, plus one-click CSV exports.

## Technology Stack
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (ES6+ modules), Bootstrap 5, Bootstrap Icons, Chart.js, qrcode.js, html5-qrcode
- **Backend:** Python 3.12, AWS Lambda, Amazon API Gateway HTTP API, boto3
- **Database:** Amazon DynamoDB (Single-Table Design, `PAY_PER_REQUEST`, GSI1 + GSI2)
- **Auth & Storage:** Amazon Cognito User Pool, Amazon S3, Amazon CloudFront
- **IaC:** AWS SAM (`infrastructure/template.yaml`)

## Documentation
- [System Architecture](docs/architecture.md)
- [DynamoDB Single-Table Design](docs/database-design.md)
- [API Documentation](docs/api-documentation.md)
- [Manual E2E Testing Checklist](docs/testing-checklist.md)
- [Demo Video Script](docs/demo-script.md)

## AWS Deployment Instructions

### Prerequisites
- AWS CLI configured (`aws configure`)
- AWS SAM CLI installed (`sam --version`)
- Python 3.12

### Step 1: Build & Deploy Backend Infrastructure
```bash
cd infrastructure
sam build
sam deploy --guided
```
Note the CloudFormation Outputs: `ApiBaseUrl`, `UserPoolClientId`, `CognitoHostedUiUrl`, and `EventPostersBucketName`.

### Step 2: Configure Frontend
Update `frontend/assets/js/config.js` with your deployed `ApiBaseUrl`, `CognitoHostedUiUrl`, and `UserPoolClientId`.

### Step 3: Host Frontend on S3 + CloudFront
Create a dedicated S3 static website bucket (or upload `frontend/` assets to your CloudFront origin bucket) and point your Cognito App Client `CallbackURLs` and `LogoutURLs` to your CloudFront domain.

### Step 4: Bootstrap First Admin User
In the AWS Cognito Console, add your admin user to the `ADMIN` group so they can approve campus organizers from `admin/organizers.html`.

## Running Automated Backend Tests
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest tests -v
```
Tests use `moto` to mock DynamoDB and S3 locally without requiring live AWS credentials.

## Security Considerations
- No AWS credentials or secrets are ever stored in frontend code.
- Identity and roles are derived strictly from API Gateway's verified Cognito JWT claims.
- QR codes contain only opaque random tokens (`secrets.token_urlsafe(32)`).
- Event deletion is blocked if `registered_count > 0` to preserve audit history.
