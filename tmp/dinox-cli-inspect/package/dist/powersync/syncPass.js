import { waitForIdleDataFlow } from './runtime.js';
import { syncNoteTokenIndex } from './tokenIndex.js';
export async function runSingleSyncPass(db, timeoutMs) {
    const idle = await waitForIdleDataFlow(db, Math.min(timeoutMs, 60_000));
    const tokenIndex = await syncNoteTokenIndex(db);
    return {
        idle,
        tokenIndex,
    };
}
