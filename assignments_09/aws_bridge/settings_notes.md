# Settings and Secrets Notes

## Why is `gradebook_token` a `SecureString`, while `submission_threshold` can be a `String`?

The `gradebook_token` is a secret because someone who obtains it could read student submission data, so it should be stored encrypted as a `SecureString`. The threshold is only a number that controls when an alert is sent, so storing it as a regular `String` is sufficient.

## When is it useful to check the environment before Parameter Store?

It is useful during local development and testing because I can set an environment variable and run the code without contacting AWS. It also lets an administrator temporarily override one value on a deployed function without changing the stored parameter.

## What happens if `WithDecryption=True` is removed?

AWS can return the encrypted text instead of the plain gradebook token, and the program may continue because it still received a string. The gradebook rejects that value later, so the visible failure is far from the missing decryption option that caused it.
