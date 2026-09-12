import boto3

def lambda_handler(event, context):
    token = event.get("queryStringParameters", {}).get("token")
    print("EXTRACTED TOKEN:", token)

    client = boto3.client("cognito-idp")
    try:
        response = client.get_user(AccessToken=token)
        principal_id = response["Username"]
        effect = "Allow"
    except Exception as e:
        print("AUTHORIZER ERROR:", str(e))
        principal_id = "user"
        effect = "Deny"

    return {
        "principalId": principal_id,
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": effect,
                "Resource": event["methodArn"]
            }]
        }
    }
