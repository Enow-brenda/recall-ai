/**
 * Reads untrusted JSON from the API field by field. Every getter checks the
 * type and throws ApiContractError on a mismatch, so a DTO is either fully
 * valid or not created at all. Fields the DTO does not ask for are ignored.
 */

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
const SAFE_URL_PROTOCOLS = new Set(['http:', 'https:'])

export class ApiContractError extends Error {
  constructor(path: string, expected: string) {
    super(`Unexpected API data at "${path}": expected ${expected}`)
    this.name = 'ApiContractError'
  }
}

export class JsonReader {
  private readonly data: Record<string, unknown>
  private readonly path: string

  constructor(json: unknown, path = '$') {
    if (typeof json !== 'object' || json === null || Array.isArray(json)) {
      throw new ApiContractError(path, 'an object')
    }
    this.data = json as Record<string, unknown>
    this.path = path
  }

  string(key: string): string {
    const value = this.data[key]
    if (typeof value !== 'string') throw new ApiContractError(this.at(key), 'a string')
    return value
  }

  optionalString(key: string): string | null {
    const value = this.data[key]
    if (value === undefined || value === null) return null
    if (typeof value !== 'string') throw new ApiContractError(this.at(key), 'a string or null')
    return value
  }

  number(key: string): number {
    const value = this.data[key]
    if (typeof value !== 'number' || !Number.isFinite(value)) throw new ApiContractError(this.at(key), 'a number')
    return value
  }

  optionalNumber(key: string): number | null {
    const value = this.data[key]
    return value === undefined || value === null ? null : this.number(key)
  }

  boolean(key: string): boolean {
    const value = this.data[key]
    if (typeof value !== 'boolean') throw new ApiContractError(this.at(key), 'a boolean')
    return value
  }

  optionalBoolean(key: string, fallback = false): boolean {
    const value = this.data[key]
    return value === undefined || value === null ? fallback : this.boolean(key)
  }

  uuid(key: string): string {
    const value = this.string(key)
    if (!UUID_PATTERN.test(value)) throw new ApiContractError(this.at(key), 'a UUID')
    return value
  }

  /** An id: a UUID from the server, or the sample-data / client-side ids. */
  id(key: string): string {
    const value = this.string(key)
    if (!value || value.length > 64) throw new ApiContractError(this.at(key), 'an id')
    return value
  }

  date(key: string): Date {
    const value = new Date(this.string(key))
    if (Number.isNaN(value.getTime())) throw new ApiContractError(this.at(key), 'an ISO date')
    return value
  }

  optionalDate(key: string): Date | null {
    const value = this.data[key]
    return value === undefined || value === null ? null : this.date(key)
  }

  /** A same-site path such as /api/chat/uploads/<id> (or a blob: URL in sample-data mode); anything else is refused. */
  localPath(key: string): string {
    const value = this.string(key)
    const isPath = value.startsWith('/') && !value.startsWith('//')
    if (!isPath && !value.startsWith('blob:')) throw new ApiContractError(this.at(key), 'a local path')
    return value
  }

  oneOf<T extends string>(key: string, allowed: readonly T[]): T {
    const value = this.string(key)
    if (!(allowed as readonly string[]).includes(value)) {
      throw new ApiContractError(this.at(key), `one of ${allowed.join(', ')}`)
    }
    return value as T
  }

  /** An http(s) link, or null. Anything else (javascript:, data:...) is dropped. */
  safeUrl(key: string): string | null {
    const value = this.optionalString(key)
    if (!value) return null
    try {
      return SAFE_URL_PROTOCOLS.has(new URL(value).protocol) ? value : null
    } catch {
      return null
    }
  }

  object<T>(key: string, parse: (json: unknown, path: string) => T): T {
    return parse(this.data[key], this.at(key))
  }

  optionalObject<T>(key: string, parse: (json: unknown, path: string) => T): T | null {
    const value = this.data[key]
    return value === undefined || value === null ? null : parse(value, this.at(key))
  }

  list<T>(key: string, parse: (json: unknown, path: string) => T): T[] {
    return readList(this.data[key], parse, this.at(key))
  }

  optionalList<T>(key: string, parse: (json: unknown, path: string) => T): T[] {
    const value = this.data[key]
    return value === undefined || value === null ? [] : readList(value, parse, this.at(key))
  }

  private at(key: string): string {
    return `${this.path}.${key}`
  }
}

export function readList<T>(json: unknown, parse: (json: unknown, path: string) => T, path = '$'): T[] {
  if (!Array.isArray(json)) throw new ApiContractError(path, 'a list')
  return json.map((item, index) => parse(item, `${path}[${index}]`))
}
