import { stringify as stringifyYaml } from 'yaml';
export function toYaml(value) {
    return stringifyYaml(value, {
        lineWidth: 0,
        indent: 2,
    });
}
export function printYaml(value) {
    process.stdout.write(toYaml(value));
}
