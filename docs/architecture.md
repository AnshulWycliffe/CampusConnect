# CampusConnect — System Architecture

**Tagline:** One Campus. Every Event. One Platform.

## Architecture Diagram

```
  [ Student / Organizer / Admin Browser ]
    (HTML5 + CSS3 + Vanilla ES6+ JS + Bootstrap 5)
                    |
                    v
         [ Amazon CloudFront ]
                    |
                    v
    [ Amazon S3 (Static Website Assets) ]
                    |
                    v
    [ Amazon API Gateway HTTP API ] <---> [ Amazon Cognito User Pool (PKCE JWT) ]
                    |
                    v
      [ AWS Lambda (Python 3.12) ]
         |                  |
         v                  v
 [ Amazon DynamoDB ]   [ Amazon S3 (Event Posters) ]
  (Single-Table +        (Presigned PUT/GET URLs)
   GSI1 & GSI2)
```

## AWS Services Breakdown

1. **Amazon CloudFront & S3 (Frontend Hosting):** Serves static HTML/CSS/JS assets globally over HTTPS with low latency.
2. **Amazon Cognito User Pool:** Handles student sign-up, email verification, Hosted UI OAuth2 Authorization Code Flow with PKCE, and RBAC groups (`STUDENT`, `ORGANIZER`, `ADMIN`).
3. **Amazon API Gateway HTTP API:** Routes REST JSON API requests with a native `CognitoJwtAuthorizer` validating JWT signatures and expiration before invoking Lambda.
4. **AWS Lambda (Python 3.12):** Executes all business logic, role-based authorization, atomic registration/attendance transactions, CSV generation, and S3 presigned URL creation.
5. **Amazon DynamoDB:** Single-table design (`CampusConnect`) with `PAY_PER_REQUEST` billing, Point-in-Time Recovery, and two GSIs (`GSI1`, `GSI2`) supporting all access patterns with zero table scans.
6. **Amazon S3 (Posters Bucket):** Private bucket with public access blocked; organizers upload posters directly via short-lived (300s) S3 presigned `PUT` URLs.

## Security Controls
- **Zero Client Secrets / Zero AWS Keys in Frontend:** Frontend uses OAuth2 PKCE (no client secret) and never embeds AWS credentials.
- **Identity Derived from Verified JWT Claims:** Lambda reads `sub` and `cognito:groups` strictly from API Gateway's verified JWT authorizer context.
- **Opaque QR Tickets:** QR codes encode only `secrets.token_urlsafe(32)` — never student emails, names, or phone numbers.
- **Atomic Concurrency Guarantees:** `TransactWriteItems` prevents overbooking, duplicate registrations, and duplicate QR check-ins.
