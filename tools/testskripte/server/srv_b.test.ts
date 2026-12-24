import { before, after } from 'node:test';
import { globalSetup, globalTeardown } from '../../../server/test/harness.ts';
before(globalSetup); after(globalTeardown);
import '../../../server/test/suites/clanwar.suite.ts';
import '../../../server/test/suites/friendly.suite.ts';
import '../../../server/test/suites/dungeon.suite.ts';
import '../../../server/test/suites/events.suite.ts';
