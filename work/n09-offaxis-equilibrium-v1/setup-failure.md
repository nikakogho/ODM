No simulation ran. The diagnostic driver raised
`TypeError: bad operand type for abs(): 'tuple'` while checking its imported
zero velocity. The follow-up review also corrected `Point.local` to the
actual `Point.position` field before the next run. No physical failure or
successful retention is inferred from this setup defect.
