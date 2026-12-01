export class SupportRequestDto {
  readonly message: string
  readonly name: string
  readonly email: string
  readonly category: string

  constructor(message: string, name: string = '', email: string = '', category: string = '') {
    this.message = message
    this.name = name
    this.email = email
    this.category = category
  }

  toJson(): Record<string, unknown> {
    return { name: this.name, email: this.email, category: this.category, message: this.message }
  }
}
