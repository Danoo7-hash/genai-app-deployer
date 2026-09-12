import boto3
import os

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('GenAIAppConnections')

def lambda_handler(event, context):
    connection_id = event['requestContext']['connectionId']

    table.put_item(Item={
        'connectionId': connection_id
    })

    return {
        'statusCode': 200,
        'body': 'Connected.'
    }
