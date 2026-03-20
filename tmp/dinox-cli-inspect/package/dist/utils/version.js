import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
function readPackageJson() {
    const dirname = path.dirname(fileURLToPath(import.meta.url));
    const pkgPath = path.resolve(dirname, '..', '..', 'package.json');
    const raw = fs.readFileSync(pkgPath, 'utf8');
    return JSON.parse(raw);
}
export function getPackageVersion() {
    try {
        const pkg = readPackageJson();
        if (typeof pkg?.version === 'string' && pkg.version.trim()) {
            return pkg.version.trim();
        }
    }
    catch {
        // ignore
    }
    return '0.0.0';
}
