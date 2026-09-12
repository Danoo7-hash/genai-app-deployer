import boto3
import json
import os

sqs = boto3.client('sqs')
QUEUE_URL = os.environ['SQS_QUEUE_URL']  # you'll need to add this env var

def lambda_handler(event, context):
    connection_id = event['requestContext']['connectionId']
    domain = event['requestContext']['domainName']
    stage = event['requestContext']['stage']

    endpoint_url = f"https://{domain}/{stage}"
    client = boto3.client('apigatewaymanagementapi', endpoint_url=endpoint_url)

    try:
        body = json.loads(event.get('body', '{}'))
        action = body.get('action')
        message = body.get('message', '')

        if action != 'sendMessage' or not message:
            client.post_to_connection(
                ConnectionId=connection_id,
                Data=json.dumps({"error": "Unrecognized action. Please use 'sendMessage'."}).encode('utf-8')
            )
            return {'statusCode': 200}

        sqs.send_message(
            QueueUrl=QUEUE_URL,
            MessageBody=json.dumps({
                "connectionId": connection_id,
                "message": message
            }),
            MessageGroupId=connection_id  # required for FIFO queues
        )

    except Exception as e:
        print(f"Error: {str(e)}")
        client.post_to_connection(
            ConnectionId=connection_id,
            Data=json.dumps({"error": "Internal server error"}).encode('utf-8')
        )

    return {'statusCode': 200}
