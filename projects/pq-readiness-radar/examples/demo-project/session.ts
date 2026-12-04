// Synthetic literal-call examples. No runtime claim is made for this fixture.
import * as crypto from 'node:crypto';

export function example() {
  const pair = crypto.generateKeyPairSync('rsa', { modulusLength: 3072 });
  const digest = crypto.createHash('sha256');
  return { pair, digest };
}

