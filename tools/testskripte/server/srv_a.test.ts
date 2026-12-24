import { before, after } from 'node:test';
import { globalSetup, globalTeardown } from '../../../server/test/harness.ts';
before(globalSetup); after(globalTeardown);
import '../../../server/test/suites/battle.suite.ts';
