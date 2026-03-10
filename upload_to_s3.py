import argparse
import os
import sys
import logging
import boto3
import time
import threading
from boto3.s3.transfer import TransferConfig
from botocore.exceptions import ClientError

class ProgressPercentage:
    def __init__(self, filename, filesize):
        self._filename = filename
        self._size = filesize
        self._seen_so_far = 0
        self._lock = threading.Lock()

    def __call__(self, bytes_amount):
        with self._lock:
            self._seen_so_far += bytes_amount
            if self._size > 0:
                percentage = (self._seen_so_far / self._size) * 100
                seen_mb = self._seen_so_far / (1024 * 1024)
                size_mb = self._size / (1024 * 1024)
                sys.stdout.write(
                    f"\rPROGRESS: Uploading {self._filename}  "
                    f"[{seen_mb:.2f} / {size_mb:.2f} MB]  ({percentage:.2f}%)    "
                )
                sys.stdout.flush()

def config_logger():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    if logger.hasHandlers():
        logger.handlers.clear()

    # Log to file with timestamps and log level
    file_handler = logging.FileHandler("upload.log")
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)

    # Console logging with simpler format
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = logging.Formatter('%(levelname)s: %(message)s')
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

def check_if_file_exists(s3_client, bucket_name, s3_key):
    try:
        s3_client.head_object(Bucket=bucket_name, Key=s3_key)
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            return False
        else:
            raise e

def upload_file(s3_client, file_path, bucket_name, s3_key, file_size, max_retries=5):
    MB = 1024 * 1024
    THRESHOLD = 100 * MB
    config = TransferConfig(multipart_threshold=THRESHOLD)

    for attempt in range(1, max_retries + 1):
        try:
            logging.info(f"Starting upload. File: {file_path} to s3://{bucket_name}/{s3_key} (size: {file_size} bytes)")
            
            s3_client.upload_file(
                file_path, 
                bucket_name, 
                s3_key, 
                Config=config,
                Callback=ProgressPercentage(file_path, file_size)
            )
            sys.stdout.write("\n")
            sys.stdout.flush()
            logging.info(f"Upload successful.")
            return True
        
        except ClientError as e:
            logging.error(f"ClientError on attempt {attempt}: {e}") 
        except Exception as e:
            logging.error(f"Error on attempt {attempt}: {e}")
        
        if attempt < max_retries:
            time.sleep(2 ** attempt)  # Exponential backoff
    
    logging.error(f"Failed to upload after {max_retries} attempts.")
    return False

def main():
    parser = argparse.ArgumentParser(
        description="Upload a file to an S3 bucket.",
        epilog="Example usage: python upload_to_s3.py --file path/to/file.txt --bucket bucket-name --key file.txt"
    )

    parser.add_argument("--file", required=True, help="Path to the file to be uploaded.")
    parser.add_argument("--bucket", required=True, help="Name of the S3 bucket.")
    parser.add_argument("--key", help="Optional: Destination key/prefix.")
    parser.add_argument("--profile", help="Optional: AWS CLI profile.")
    parser.add_argument("--overwrite", action="store_true", help="Optional: Overwrite the file if it already exists in S3 without prompting.")
    parser.add_argument("--generate-presigned-url", action="store_true", help="Optional: Generate a pre-signed URL for the uploaded file after successful upload.")
    args = parser.parse_args()

    # Configure logging
    config_logger()

    # Validate file path
    if not os.path.isfile(args.file):
        logging.error(f"File not found: {args.file}")
        sys.exit(1)
    
    file_size = os.path.getsize(args.file)

    # File key 
    if args.key:
        s3_key = args.key
    else:
        s3_key = os.path.basename(args.file)

    try:
        if args.profile:
            session = boto3.Session(profile_name=args.profile)
            s3_client = session.client('s3')
        else:
            # Use default credentials or env variables
            s3_client = boto3.client('s3')

    except Exception as e:
        logging.error(f"Error initializing S3 client: {e}")
        sys.exit(1)

    # Check if file already exists in S3
    try:
        logging.info(f"Checking if file s3://{args.bucket}/{s3_key} already exists...")
        
        if check_if_file_exists(s3_client, args.bucket, s3_key):
            if args.overwrite:
                logging.info(f"Overwriting existing file s3://{args.bucket}/{s3_key}.")
            else:
                answer = input(f"File s3://{args.bucket}/{s3_key} already exists. Do you want to overwrite it? (y/n): ").strip().lower()
                if answer.lower() not in ['y', 'yes']:
                    logging.info("Upload cancelled by user.")
                    sys.exit(0)
            
            logging.info(f"Overwriting existing file s3://{args.bucket}/{s3_key}.")
    except Exception as e:
        logging.error(f"Error checking if file exists: {e}")
        sys.exit(1)

    # Generate pre-signed URL if requested
    if args.generate_presigned_url:
        logging.info("Generating pre-signed URL for the uploaded file...")
        try:
            presigned_url = s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': args.bucket, 'Key': s3_key},
                ExpiresIn=3600  # URL valid for 1 hour
            )
            logging.info(f"Pre-signed URL: {presigned_url}")
        except ClientError as e:
            logging.error(f"Error generating pre-signed URL: {e}")
            sys.exit(1)

    if not upload_file(s3_client, args.file, args.bucket, s3_key, file_size):
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.stdout.write("\n")
        sys.stdout.flush()
        
        logging.warning("Upload cancelled by user (Ctrl+C).")
        sys.exit(130)