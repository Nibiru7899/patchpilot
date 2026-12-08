Bug: `parse_line` treats every `"` inside a quoted field as the closing quote, so an escaped doubled quote `""` closes and immediately reopens the field and the quote is lost.
Fix: When a quote inside a quoted field is followed by another quote, append one `"` and skip the second one; only a lone quote closes the field.
