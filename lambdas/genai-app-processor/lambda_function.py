import boto3
import os
import json
from botocore.exceptions import ClientError

bedrock_runtime = boto3.client('bedrock-runtime')

websocket_domain = os.environ['WEBSOCKET_DOMAIN']
websocket_stage = os.environ['WEBSOCKET_STAGE']
endpoint_url = f"https://{websocket_domain}/{websocket_stage}"
apigw_management = boto3.client('apigatewaymanagementapi', endpoint_url=endpoint_url)
dynamodb = boto3.resource('dynamodb')
connections_table = dynamodb.Table('GenAIAppConnections')


def send_to_client(connection_id, data):
    try:
        apigw_management.post_to_connection(
            ConnectionId=connection_id,
            Data=data
        )
        print(f"Successfully sent message to {connection_id}")

    except ClientError as e:
        error_code = e.response['Error']['Code']

        if error_code in ['GoneException', 'BadRequestException']:
            print(f"Stale connection detected: {connection_id}. Cleaning up database record...")
            try:
                connections_table.delete_item(
                    Key={'connectionId': connection_id}
                )
                print(f"Removed stale connection {connection_id} from DynamoDB.")
            except Exception as db_err:
                print(f"Failed to delete stale connection from DB: {db_err}")
        else:
            print(f"API Gateway Management API error: {e}")
            raise e


def lambda_handler(event, context):
    for record in event['Records']:
        try:
            message_body = json.loads(record['body'])
            connection_id = message_body.get('connectionId')
            user_message = message_body.get('message', '')

            if not connection_id or not user_message:
                print(f"Missing connectionId or message in record: {message_body}")
                continue

            response = bedrock_runtime.invoke_model(
                modelId='arn:aws:bedrock:ap-south-1:425816767317:inference-profile/apac.amazon.nova-lite-v1:0',
                body=json.dumps({
                    "messages": [
                        {"role": "user", "content": [{"text": user_message}]}
                    ]
                }),
                contentType='application/json',
                accept='application/json'
            )

            response_body = json.loads(response['body'].read())
            answer_text = response_body['output']['message']['content'][0]['text']

            send_to_client(connection_id, json.dumps({'message': answer_text}))

        except Exception as e:
            print(f"Error processing message: {str(e)}")

    return {'statusCode': 200}
