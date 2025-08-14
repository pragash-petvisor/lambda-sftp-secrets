import boto3
import json
import paramiko
from io import StringIO
from botocore.exceptions import ClientError

SECRET_NAME = "google/sftp/credentials"

def create_secret_if_not_exists(secret_name, secret_value):
    """
    Creates the secret if it doesn't exist.
    In real AWS (Lambda), you'd usually skip this step.
    In local dev with LocalStack, this ensures the secret exists.
    """
    client = boto3.client("secretsmanager")
    try:
        client.create_secret(
            Name=secret_name,
            SecretString=json.dumps(secret_value)
        )
        print(f"✅ Secret '{secret_name}' created.")
    except client.exceptions.ResourceExistsException:
        print(f"ℹ️ Secret '{secret_name}' already exists.")

def get_secret(secret_name):
    """
    Retrieves the secret from AWS Secrets Manager.
    Works in Lambda & local (if AWS config/creds are set).
    """
    client = boto3.client("secretsmanager")
    try:
        response = client.get_secret_value(SecretId=secret_name)
        return json.loads(response["SecretString"])
    except ClientError as e:
        print(f"❌ Failed to get secret: {e}")
        raise

def upload_to_sftp(secret, local_file_path, remote_file_path):
    host = secret["host"]
    port = secret.get("port", 22)
    username = secret["username"]
    password = secret.get("password")
    private_key_str = secret.get("private_key")

    transport = paramiko.Transport((host, port))

    if private_key_str:
        # Private key authentication
        private_key = paramiko.RSAKey.from_private_key(StringIO(private_key_str))
        transport.connect(username=username, pkey=private_key)
    else:
        # Password authentication
        transport.connect(username=username, password=password)

    sftp = paramiko.SFTPClient.from_transport(transport)
    sftp.put(local_file_path, remote_file_path)
    sftp.close()
    transport.close()
    print(f"✅ Uploaded {local_file_path} to {host}:{remote_file_path}")

if __name__ == "__main__":
    # Create a local test file
    with open("test.txt", "w") as f:
        f.write("Hello SFTP from local!")

    # Only for local dev: create the secret if it doesn't exist
    # In Lambda, you can comment this out
    create_secret_if_not_exists(
        SECRET_NAME,
        {"host":"sftp","port":22,"username":"sftpuser","password":"password","private_key":""}
    )

    # Fetch and print the secret
    secret_value = get_secret(SECRET_NAME)
    print(f"🔐 Retrieved secret: {secret_value}")
    upload_to_sftp(secret_value, "test.txt", "/upload/test.txt")
