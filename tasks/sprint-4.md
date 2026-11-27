# Sprint 4: call the same workflow through the deployed AWS endpoint
Status: outline only.
Specs: `spec/SPEC-deploy.md` (to be written; only the AWS resources it lists are allowed)
Scope: a CDK (Python) stack with S3, DynamoDB (scores table and case log), Lambdas wrapping the 4 tools, AgentCore Runtime with the Sonnet 5.5 agent, API Gateway and CloudWatch. `make deploy` and `make smoke-test`.
Deferred: real-time inductive inference, the investigator UI. If day 5 slips, AgentCore is replaced by a single Lambda.
End-to-end check: `make deploy && make smoke-test` (POST a user ID → JSON matching the local `score-case` schema). The sprint 1–3 commands must still pass.

## Phase 4.1: CDK skeleton, with S3 and DynamoDB loaded from the scores table
## Phase 4.2: Tool Lambdas as wrappers around the pure tool functions
## Phase 4.3: AgentCore runtime (fallback: single Lambda) and API Gateway
## Phase 4.4: CloudWatch logging, the smoke test, and idle-cost check
## Sprint 4 gate
