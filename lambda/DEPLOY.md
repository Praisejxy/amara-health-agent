# Deploying Amara to AWS Lambda (free tier)

This stays within AWS's free tier: Lambda gives 1M requests/month free
forever, which is far more than a hackathon demo needs.

## 1. Package dependencies

```bash
cd amara-health-agent
pip install -r requirements.txt -t package/
cp -r app package/
cp lambda/handler.py package/
cd package && zip -r ../amara-lambda.zip . && cd ..
```

## 2. Create the Lambda function

```bash
aws lambda create-function \
  --function-name amara-agent \
  --runtime python3.12 \
  --handler handler.handler \
  --zip-file fileb://amara-lambda.zip \
  --role <YOUR_LAMBDA_EXECUTION_ROLE_ARN> \
  --timeout 30 \
  --memory-size 512 \
  --environment "Variables={COCKROACH_DATABASE_URL=...,AWS_REGION=us-east-1,BEDROCK_CHAT_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0,BEDROCK_EMBEDDING_MODEL_ID=amazon.titan-embed-text-v2:0}"
```

Your execution role needs `bedrock:InvokeModel` permission in addition to
the default Lambda basic execution policy.

## 3. Expose it with a Function URL (simplest, free)

```bash
aws lambda create-function-url-config \
  --function-name amara-agent \
  --auth-type NONE
```

This gives you a public HTTPS URL for the demo -- no API Gateway needed,
which keeps this fully within free tier and simple to set up before the
deadline.

## 4. Enable Bedrock model access

In the AWS Console: Bedrock -> Model access -> request access to
Anthropic Claude 3.5 Sonnet and Amazon Titan Text Embeddings V2. This is
free to enable; you only pay per token when the models are actually
invoked, and hackathon-scale testing costs a few cents to a few dollars
total.

## Cost control tip

If you're worried about Bedrock costs while iterating, run and test the
FastAPI app locally first (`uvicorn app.main:app --reload`) against your
free CockroachDB Serverless cluster, and only invoke Bedrock for final
testing and the demo recording.
