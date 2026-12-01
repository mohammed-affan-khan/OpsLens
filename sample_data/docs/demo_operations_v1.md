# Demo ETL Operations — version 1
This is a synthetic training framework. It is not Teradata Data Mover or AFW documentation.

## Execution lifecycle
The Demo ETL runner reads a source iterable, transforms each row, and passes the result to a sink.
The run_job function owns the attempt loop. The run_pipeline function owns row processing.
Successful completion returns the number of rows written and the successful attempt number.

## Retry policy
The default max_attempts value is 3, including the initial attempt.
Only TransientError is retried. PermanentError is immediately re-raised.
Between transient failures the runner waits base_delay_seconds multiplied by 2 to the power of attempt minus one.
After the final transient failure the runner raises RetryExhausted with the original exception chained.

## Failure investigation
For a temporary source connection failure, inspect TransientError and the attempt limit in run_job.
For a validation failure, inspect transform_row. Missing customer_id causes PermanentError.
The synthetic runner does not maintain a durable checkpoint. A retry replays the whole source.
The sink must be idempotent to avoid duplicate effects when rows are replayed.
Do not assume this example is safe for production data movement.

## Configuration
Version 1 uses max_attempts=3 and base_delay_seconds=0.5.
The YAML file illustrates these defaults; the Python caller must explicitly pass overrides.
The runner does not automatically load the YAML file.

## Monitoring
The function returns rows_written and attempts on success. It raises an exception on failure.
This example has no scheduler, no database credentials, and no external service connection.
