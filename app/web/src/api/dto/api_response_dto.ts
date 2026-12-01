import { JsonReader } from '../json'

/** The envelope every API response comes in; `data` is parsed by the caller's DTO. */
export class ApiResponseDto<T> {
  readonly success: boolean
  readonly statusCode: number
  readonly message: string
  readonly errors: string | null
  readonly data: T | null

  constructor(success: boolean, statusCode: number, message: string, errors: string | null, data: T | null) {
    this.success = success
    this.statusCode = statusCode
    this.message = message
    this.errors = errors
    this.data = data
  }

  static fromJson<T>(json: unknown, parseData: (json: unknown, path: string) => T): ApiResponseDto<T> {
    const r = new JsonReader(json)
    const success = r.boolean('success')
    return new ApiResponseDto(
      success,
      r.number('status_code'),
      r.optionalString('message') ?? '',
      r.optionalString('errors'),
      success ? r.optionalObject('data', parseData) : null,
    )
  }
}

/** For endpoints that answer with no data. */
export function parseNothing(): null {
  return null
}
