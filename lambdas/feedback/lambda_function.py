import json
import boto3
import uuid
from datetime import datetime

s3 = boto3.client('s3')
BUCKET_NAME = 'genai-app-feedback-425816767317'

CORS_HEADERS = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'OPTIONS,POST',
    'Access-Control-Allow-Headers': 'Content-Type'
}

def lambda_handler(event, context):
    try:
        body = json.loads(event.get('body') or '{}')

        feedback_id = str(uuid.uuid4())
        timestamp = datetime.utcnow().isoformat()

        feedback_item = {
            'feedbackId': feedback_id,
            'timestamp': timestamp,
            'useCaseId': body.get('useCaseId', 'unknown'),
            'message': body.get('message', ''),
            'rating': body.get('rating', None)
        }

        key = f"feedback/{timestamp}_{feedback_id}.json"
        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=key,
            Body=json.dumps(feedback_item),
            ContentType='application/json'
        )

        return {
            'statusCode': 200,
            'headers': {'Content-Type': 'application/json', **CORS_HEADERS},
            'body': json.dumps({'message': 'Feedback received', 'feedbackId': feedback_id})
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json', **CORS_HEADERS},
            'body': json.dumps({'error': str(e)})
        }
