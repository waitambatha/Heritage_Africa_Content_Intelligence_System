# PAA Batch Processing - Ready to Run Guide for Ambrose
## **RDS VERSION - MODIFIED December 19, 2025**
## Uses Amazon RDS PostgreSQL

---

# STATUS: READY TO GO ✅

| Item | Status |
|------|--------|
| **Tier** | Tier 2 ✅ |
| **Batch Limit** | 100,000 per batch ✅ |
| **PAAs to Process** | 119,000 |
| **Batches Needed** | 2 (100K + 19K) |
| **Estimated Cost** | ~$357 (Sonnet) |
| **Time to Complete** | ~24 hours |

---

# STEP 1: INSTALL ANTHROPIC SDK

```bash
pip install anthropic
```

---

# STEP 2: SET YOUR API KEY

```bash
export ANTHROPIC_API_KEY="your-api-key-here"
```

Or get it from: https://console.anthropic.com → API Keys → Create Key

---

# STEP 3: EXPORT YOUR PAA DATA FROM RDS

First, export your PAA data from Amazon RDS to JSON.

Save this as `export_paa_data.py`:

```python
#!/usr/bin/env python3
"""Export PAA data from Amazon RDS to JSON for batch processing."""

import json
import asyncpg
import asyncio
import ssl

# Your RDS connection string
DATABASE_URL = "postgresql://heritage_admin:YOUR_PASSWORD@heritage-africa-db.xxxxx.us-east-1.rds.amazonaws.com:5432/heritage_africa"

def get_ssl_context():
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    return ssl_context

async def export_paas():
    """Export PAAs that need processing."""
    
    conn = await asyncpg.connect(DATABASE_URL, ssl=get_ssl_context())
    
    # Get PAAs that haven't been processed yet
    rows = await conn.fetch("""
        SELECT 
            question_id::text as paa_id,
            question_text,
            COALESCE(
                (SELECT array_agg(search_text) 
                 FROM heritage_africa.related_searches rs 
                 WHERE rs.parent_paa_id = pq.question_id),
                ARRAY[]::text[]
            ) as related_searches
        FROM heritage_africa.paa_questions pq
        WHERE related_searches_processed = FALSE
           OR related_searches_processed IS NULL
        ORDER BY created_at
    """)
    
    await conn.close()
    
    # Convert to list of dicts
    paas = []
    for row in rows:
        paas.append({
            "paa_id": row['paa_id'],
            "question_text": row['question_text'],
            "related_searches": list(row['related_searches']) if row['related_searches'] else []
        })
    
    # Save to JSON
    with open('paa_data.json', 'w') as f:
        json.dump(paas, f, indent=2)
    
    print(f"✅ Exported {len(paas)} PAAs to paa_data.json")
    return paas

if __name__ == "__main__":
    asyncio.run(export_paas())
```

Run it:
```bash
python export_paa_data.py
```

This creates `paa_data.json` with the format:

```json
[
  {
    "paa_id": "uuid-1",
    "question_text": "Is Ghana safe for Americans?",
    "related_searches": [
      "Ghana visa requirements for US citizens",
      "Best time to visit Ghana",
      "Ghana heritage tours"
    ]
  },
  {
    "paa_id": "uuid-2", 
    "question_text": "What vaccinations do I need for Tanzania?",
    "related_searches": [
      "Tanzania malaria risk",
      "Yellow fever certificate Tanzania",
      "Tanzania travel health"
    ]
  }
]
```

Export this from your database to a file called `paa_data.json`

---

# STEP 4: THE BATCH PROCESSING SCRIPT

Save this as `submit_paa_batches.py`:

```python
#!/usr/bin/env python3
"""
Heritage Africa PAA Batch Processing Script
Submits PAAs to Anthropic Batch API for Related Searches analysis
"""

import anthropic
import json
import os
from datetime import datetime

# Initialize client
client = anthropic.Anthropic()

# The analysis prompt for Related Searches
ANALYSIS_PROMPT = """Analyze these Related Searches for the PAA question below.

## PAA Question
{question_text}

## Related Searches
{related_searches}

## Your Task
Analyze what these Related Searches reveal about the searcher's intent and journey stage.

Return ONLY valid JSON in this exact format:
{{
  "interpretation_signals": [
    {{"signal": "description of what this reveals", "confidence": 0.85}}
  ],
  "journey_stage_indicators": {{
    "awareness": 0.2,
    "consideration": 0.5,
    "decision": 0.2,
    "logistics": 0.1
  }},
  "common_next_questions": [
    "Predicted next question 1",
    "Predicted next question 2",
    "Predicted next question 3"
  ],
  "confidence_adjustments": {{
    "interpretation_type": 0.05
  }},
  "market_segment": "diaspora_heritage|luxury_safari|both"
}}
"""

def load_paa_data(filepath: str) -> list:
    """Load PAA data from JSON file."""
    print(f"Loading PAA data from {filepath}...")
    with open(filepath, 'r') as f:
        data = json.load(f)
    print(f"Loaded {len(data)} PAAs")
    return data

def create_batch_requests(paas: list) -> list:
    """Convert PAA records to batch request format."""
    requests = []
    
    for paa in paas:
        # Format related searches as bullet list
        related_list = "\n".join(f"- {rs}" for rs in paa.get('related_searches', []))
        
        prompt = ANALYSIS_PROMPT.format(
            question_text=paa['question_text'],
            related_searches=related_list
        )
        
        request = {
            "custom_id": f"paa-{paa['paa_id']}",
            "params": {
                "model": "claude-sonnet-4-5-20250514",  # Using Sonnet for cost efficiency
                "max_tokens": 1024,
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }
        }
        requests.append(request)
    
    return requests

def write_batch_file(requests: list, filename: str):
    """Write requests to JSONL file for batch submission."""
    print(f"Writing {len(requests)} requests to {filename}...")
    with open(filename, 'w') as f:
        for req in requests:
            f.write(json.dumps(req) + '\n')
    print(f"Created {filename}")

def submit_batch(jsonl_filepath: str, batch_name: str) -> str:
    """Submit a batch file to Anthropic API."""
    print(f"\nSubmitting batch: {batch_name}")
    print(f"File: {jsonl_filepath}")
    
    # Create the batch
    with open(jsonl_filepath, 'r') as f:
        lines = f.readlines()
    
    requests = [json.loads(line) for line in lines]
    
    print(f"Submitting {len(requests)} requests...")
    
    batch = client.batches.create(
        requests=requests
    )
    
    print(f"✅ Batch submitted successfully!")
    print(f"   Batch ID: {batch.id}")
    print(f"   Status: {batch.processing_status}")
    
    return batch.id

def check_batch_status(batch_id: str):
    """Check the status of a batch."""
    batch = client.batches.retrieve(batch_id)
    
    print(f"\nBatch: {batch_id}")
    print(f"Status: {batch.processing_status}")
    print(f"Request counts: {batch.request_counts}")
    
    return batch

def download_results(batch_id: str, output_file: str):
    """Download results from a completed batch."""
    print(f"\nDownloading results for batch {batch_id}...")
    
    # Get the batch to check status
    batch = client.batches.retrieve(batch_id)
    
    if batch.processing_status != "ended":
        print(f"Batch not complete. Status: {batch.processing_status}")
        return None
    
    # Stream results to file
    results = []
    for result in client.batches.results(batch_id):
        results.append({
            "custom_id": result.custom_id,
            "result": result.result.message.content[0].text if result.result else None,
            "error": str(result.error) if result.error else None
        })
    
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"✅ Downloaded {len(results)} results to {output_file}")
    return results

def main():
    """Main execution flow."""
    
    print("=" * 60)
    print("Heritage Africa PAA Batch Processing")
    print(f"Started: {datetime.now()}")
    print("=" * 60)
    
    # Step 1: Load PAA data
    paa_data = load_paa_data("paa_data.json")
    
    # Step 2: Split into batches (max 100K per batch)
    BATCH_SIZE = 100000
    
    batch_1_data = paa_data[:BATCH_SIZE]
    batch_2_data = paa_data[BATCH_SIZE:]
    
    print(f"\nSplit into batches:")
    print(f"  Batch 1: {len(batch_1_data)} PAAs")
    print(f"  Batch 2: {len(batch_2_data)} PAAs")
    
    # Step 3: Create batch request files
    if batch_1_data:
        requests_1 = create_batch_requests(batch_1_data)
        write_batch_file(requests_1, "batch_1_requests.jsonl")
    
    if batch_2_data:
        requests_2 = create_batch_requests(batch_2_data)
        write_batch_file(requests_2, "batch_2_requests.jsonl")
    
    # Step 4: Submit batches
    batch_ids = []
    
    if batch_1_data:
        batch_1_id = submit_batch("batch_1_requests.jsonl", "PAA Batch 1 (100K)")
        batch_ids.append(("batch_1", batch_1_id))
    
    if batch_2_data:
        batch_2_id = submit_batch("batch_2_requests.jsonl", f"PAA Batch 2 ({len(batch_2_data)})")
        batch_ids.append(("batch_2", batch_2_id))
    
    # Step 5: Save batch IDs for later retrieval
    with open("batch_ids.json", 'w') as f:
        json.dump(batch_ids, f, indent=2)
    
    print("\n" + "=" * 60)
    print("SUBMISSION COMPLETE")
    print("=" * 60)
    print(f"\nBatch IDs saved to batch_ids.json")
    print(f"\nNext steps:")
    print(f"1. Wait ~24 hours for processing")
    print(f"2. Run: python check_batch_status.py")
    print(f"3. When complete, run: python download_results.py")
    
    return batch_ids

if __name__ == "__main__":
    main()
```

---

# STEP 5: CHECK STATUS SCRIPT

Save this as `check_batch_status.py`:

```python
#!/usr/bin/env python3
"""Check status of submitted batches."""

import anthropic
import json

client = anthropic.Anthropic()

def main():
    # Load batch IDs
    with open("batch_ids.json", 'r') as f:
        batch_ids = json.load(f)
    
    print("Batch Status Report")
    print("=" * 60)
    
    all_complete = True
    
    for batch_name, batch_id in batch_ids:
        batch = client.batches.retrieve(batch_id)
        
        status = batch.processing_status
        counts = batch.request_counts
        
        print(f"\n{batch_name}: {batch_id}")
        print(f"  Status: {status}")
        print(f"  Succeeded: {counts.succeeded}")
        print(f"  Failed: {counts.errored}")
        print(f"  Processing: {counts.processing}")
        
        if status != "ended":
            all_complete = False
    
    print("\n" + "=" * 60)
    if all_complete:
        print("✅ ALL BATCHES COMPLETE! Run download_results.py")
    else:
        print("⏳ Still processing. Check again later.")

if __name__ == "__main__":
    main()
```

---

# STEP 6: DOWNLOAD RESULTS SCRIPT

Save this as `download_results.py`:

```python
#!/usr/bin/env python3
"""Download results from completed batches."""

import anthropic
import json
from datetime import datetime

client = anthropic.Anthropic()

def download_batch_results(batch_id: str) -> list:
    """Download all results from a batch."""
    results = []
    
    for result in client.batches.results(batch_id):
        paa_id = result.custom_id.replace("paa-", "")
        
        if result.result:
            try:
                # Parse the JSON response
                analysis = json.loads(result.result.message.content[0].text)
                results.append({
                    "paa_id": paa_id,
                    "success": True,
                    "analysis": analysis
                })
            except json.JSONDecodeError:
                results.append({
                    "paa_id": paa_id,
                    "success": False,
                    "error": "Invalid JSON response",
                    "raw_response": result.result.message.content[0].text
                })
        else:
            results.append({
                "paa_id": paa_id,
                "success": False,
                "error": str(result.error) if result.error else "Unknown error"
            })
    
    return results

def main():
    # Load batch IDs
    with open("batch_ids.json", 'r') as f:
        batch_ids = json.load(f)
    
    all_results = []
    
    for batch_name, batch_id in batch_ids:
        print(f"Downloading {batch_name}...")
        
        # Check if complete
        batch = client.batches.retrieve(batch_id)
        if batch.processing_status != "ended":
            print(f"  ⚠️ Batch not complete. Status: {batch.processing_status}")
            continue
        
        results = download_batch_results(batch_id)
        all_results.extend(results)
        print(f"  ✅ Downloaded {len(results)} results")
    
    # Save all results
    output_file = f"paa_analysis_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    # Summary
    successful = sum(1 for r in all_results if r.get('success'))
    failed = len(all_results) - successful
    
    print("\n" + "=" * 60)
    print("DOWNLOAD COMPLETE")
    print("=" * 60)
    print(f"Total results: {len(all_results)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Output file: {output_file}")

if __name__ == "__main__":
    main()
```

---

# STEP 7: IMPORT RESULTS TO DATABASE (Amazon RDS)

Save this as `import_to_database.py`:

```python
#!/usr/bin/env python3
"""Import batch results back into the database (Amazon RDS PostgreSQL)."""

import json
import asyncpg
import asyncio
import ssl
from datetime import datetime

# Amazon RDS Connection
# Format: postgresql://username:password@endpoint:port/database
DATABASE_URL = "postgresql://heritage_admin:YOUR_PASSWORD@heritage-africa-db.xxxxx.us-east-1.rds.amazonaws.com:5432/heritage_africa"

# RDS requires SSL - create SSL context
def get_ssl_context():
    """Create SSL context for RDS connection."""
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE  # For RDS, or use CERT_REQUIRED with RDS CA cert
    return ssl_context

async def import_results(results_file: str):
    """Import analysis results to database."""
    
    # Load results
    with open(results_file, 'r') as f:
        results = json.load(f)
    
    # Connect to RDS with SSL
    conn = await asyncpg.connect(
        DATABASE_URL,
        ssl=get_ssl_context()
    )
    
    imported = 0
    errors = 0
    
    for result in results:
        if not result.get('success'):
            errors += 1
            continue
        
        try:
            paa_id = result['paa_id']
            analysis = result['analysis']
            
            # Update the PAA record with analysis
            await conn.execute("""
                UPDATE heritage_africa.paa_questions
                SET 
                    related_searches_enrichment = $2,
                    related_searches_processed = TRUE,
                    processed_at = $3
                WHERE question_id = $1
            """, 
            paa_id,
            json.dumps(analysis),
            datetime.utcnow()
            )
            
            imported += 1
            
            if imported % 1000 == 0:
                print(f"Imported {imported} records...")
                
        except Exception as e:
            print(f"Error importing {paa_id}: {e}")
            errors += 1
    
    await conn.close()
    
    print(f"\n✅ Import complete: {imported} successful, {errors} errors")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python import_to_database.py <results_file.json>")
        sys.exit(1)
    
    asyncio.run(import_results(sys.argv[1]))
```

---

# QUICK START COMMANDS

```bash
# 1. Install dependencies
pip install anthropic asyncpg

# 2. Set API key
export ANTHROPIC_API_KEY="sk-ant-..."

# 3. Update DATABASE_URL in export_paa_data.py with your RDS credentials

# 4. Export PAAs from RDS (creates paa_data.json)
python export_paa_data.py

# 5. Submit batches (takes ~5 minutes)
python submit_paa_batches.py

# 6. Check status (run periodically)
python check_batch_status.py

# 7. When complete, download results
python download_results.py

# 8. Import back to RDS
python import_to_database.py paa_analysis_results_XXXXXXXX.json
```

---

# EXPECTED TIMELINE

| Time | Action |
|------|--------|
| **Now** | Run `submit_paa_batches.py` |
| **+5 min** | Both batches submitted |
| **+6-12 hours** | Check status (often done early) |
| **+24 hours max** | Results guaranteed ready |
| **+24.5 hours** | Download and import complete |

---

# COST BREAKDOWN

| Item | Tokens | Rate (Sonnet, 50% off) | Cost |
|------|--------|------------------------|------|
| Input | 59.5M | $1.50/M | $89 |
| Output | 35.7M | $7.50/M | $268 |
| **TOTAL** | | | **~$357** |

Your current balance: $37.14
**You need to add ~$320 in credits before running.**

---

# TROUBLESHOOTING

### "Insufficient credits"
→ Go to Billing → Buy Credits → Add at least $350

### "Rate limit exceeded"
→ You're on Tier 2, this shouldn't happen. If it does, wait 1 minute and retry.

### "Batch failed"
→ Check `batch.request_counts.errored` - some individual requests may fail
→ Failed requests will have error details in the results

### JSON parse errors in results
→ Some responses may not be valid JSON. The download script handles this.

---

# AMAZON RDS CONNECTION DETAILS

### Finding Your RDS Endpoint

1. Go to AWS Console → RDS → Databases
2. Click on your database instance
3. Copy the **Endpoint** (looks like: `heritage-africa-db.xxxxx.us-east-1.rds.amazonaws.com`)
4. Port is typically `5432`

### Connection String Format

```
postgresql://USERNAME:PASSWORD@ENDPOINT:5432/DATABASE_NAME
```

Example:
```
postgresql://heritage_admin:MySecurePass123@heritage-africa-db.cluster-abc123.us-east-1.rds.amazonaws.com:5432/heritage_africa
```

### RDS Security Group

Make sure your RDS security group allows inbound connections on port 5432 from wherever you're running the import script.

### Required Python Packages for RDS

```bash
pip install asyncpg
```

### If Using IAM Authentication Instead of Password

```python
import boto3

def get_rds_auth_token():
    client = boto3.client('rds', region_name='us-east-1')
    token = client.generate_db_auth_token(
        DBHostname='heritage-africa-db.xxxxx.us-east-1.rds.amazonaws.com',
        Port=5432,
        DBUsername='heritage_admin'
    )
    return token

# Then use token as password in connection string
```

---

*Created: December 19, 2025*
*For: Ambrose - Heritage Africa PAA Processing*
