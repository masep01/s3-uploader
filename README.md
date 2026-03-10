# 🚀 AWS S3 CLI Uploader

A robust Python command-line script to upload files to Amazon S3. It handles large files using multipart uploads and includes progress tracking, exponential backoff retries, and overwrite protection.

## ✨ Features

- **📦 Multipart Uploads:** Optimized for large files out of the box.
- **🛡️ Overwrite Protection:** Checks S3 before uploading and prompts for confirmation.
- **🔄 Smart Retries:** Exponential backoff ensures transient network errors don't kill your upload.
- **🔗 Pre-signed URLs:** Optionally generate a 1-hour valid download link immediately after uploading.
- **📊 Real-time Progress:** Clean CLI progress bar (MB and percentage).
- **📝 Dual Logging:** Outputs clean info to stdout and detailed timestamps to `upload.log`.

## 🛠️ Installation

1. Clone this repository and navigate to the directory.
```
git clone https://github.com/masep01/s3-uploader
```

2. Install the required dependency (`boto3`):
```bash
pip install boto3

```

3. Ensure you have your AWS credentials configured (e.g., via `aws configure`, environment variables, or an IAM role).

## 💻 Usage

```bash
python upload_to_s3.py --file <path> --bucket <name> [options]

```

### ⚙️ Options

| Argument | Description | Required |
| --- | --- | --- |
| `--file` | Local path to the file you want to upload. | ✅ |
| `--bucket` | Destination S3 bucket name. | ✅ |
| `--key` | S3 object key. Defaults to the original filename. | ❌ |
| `--profile` | AWS CLI profile name to use for credentials. | ❌ |
| `--overwrite` | Overwrite the file in S3 without prompting. | ❌ |
| `--generate-presigned-url` | Generate a 1-hour pre-signed URL after uploading. | ❌ |

## 🚀 Examples

**Basic upload:**

```bash
python upload_to_s3.py --file database_dump.tar.gz --bucket my-backups

```

**Upload with specific S3 key and AWS profile:**

```bash
python upload_to_s3.py --file local_data.csv --bucket my-data-lake --key raw/2026/data.csv --profile data-eng

```

**Force overwrite and get a download link:**

```bash
python upload_to_s3.py --file report.pdf --bucket shared-docs --overwrite --generate-presigned-url

```