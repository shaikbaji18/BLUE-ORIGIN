export interface ModerationResult {
  allowed: boolean;
  reason?: string;
  severity?: 'profanity' | 'spam' | 'false-claim' | 'quality';
  flaggedTerms: string[];
}

// Common profanity / abusive word list (checked on word boundaries, case-insensitive)
const PROFANITY_TERMS = [
  'fuck',
  'fucking',
  'fucker',
  'shit',
  'bullshit',
  'bitch',
  'asshole',
  'bastard',
  'dick',
  'pussy',
  'slut',
  'whore',
  'cunt',
  'idiot',
  'moron',
  'stupid',
  'scammer',
  'madarchod',
  'behenchod',
  'bhenchod',
  'chutiya',
  'gaandu',
  'harami',
  'kutta',
  'saala',
  'randi',
  'bhosdike',
  'lodu',
];

// Clearly misleading / fake / scam-spam phrases
const FALSE_CLAIM_PATTERNS = [
  /\b100%\s*free\s*money\b/i,
  /\bearn\s*\$?\d{4,}\s*(a\s*day|daily|per\s*day)\b/i,
  /\bguaranteed\s+crores?\b/i,
  /\bfake\s+certificate\s+for\s+sale\b/i,
  /\bbuy\s+reviews?\b/i,
  /\bclick\s+here\s+to\s+win\b/i,
  /\bcrypto\s+giveaway\b/i,
  /\btelegram\.me|t\.me\/|bit\.ly\/|tinyurl\.com/i,
];

/**
 * Automatic client-side review moderation & monitoring filter.
 * NOTE: Always mirror these checks on your Django backend API when persisting reviews.
 */
export function moderateReview(name: string, text: string): ModerationResult {
  const combined = `${name} ${text}`.trim();
  const normalized = combined
    .toLowerCase()
    .replace(/[@4]/g, 'a')
    .replace(/[1!|]/g, 'i')
    .replace(/[0]/g, 'o')
    .replace(/[3]/g, 'e')
    .replace(/[$5]/g, 's')
    .replace(/[*_\-.]/g, '');

  // 1. Check profanity / cuss words
  const matchedProfanity: string[] = [];
  for (const term of PROFANITY_TERMS) {
    const regex = new RegExp(`\\b${term}\\b`, 'i');
    if (regex.test(combined) || regex.test(normalized)) {
      matchedProfanity.push(term);
    }
  }
  if (matchedProfanity.length > 0) {
    return {
      allowed: false,
      severity: 'profanity',
      reason: 'Automatically removed: contains abusive or inappropriate language.',
      flaggedTerms: matchedProfanity,
    };
  }

  // 2. Check spam URLs / misleading false claims
  for (const pattern of FALSE_CLAIM_PATTERNS) {
    const match = combined.match(pattern);
    if (match) {
      return {
        allowed: false,
        severity: 'false-claim',
        reason: 'Automatically removed: contains suspicious links or false/spam claims.',
        flaggedTerms: [match[0]],
      };
    }
  }

  // 3. Check raw URL spam
  if (/https?:\/\/\S+/i.test(text)) {
    return {
      allowed: false,
      severity: 'spam',
      reason: 'Automatically removed: external links are not allowed in reviews.',
      flaggedTerms: ['URL'],
    };
  }

  // 4. Quality checks: repeated gibberish or too short
  if (text.trim().length < 10) {
    return {
      allowed: false,
      severity: 'quality',
      reason: 'Review is too short. Please share at least 10 characters of honest feedback.',
      flaggedTerms: [],
    };
  }

  if (/(.)\1{5,}/.test(text)) {
    return {
      allowed: false,
      severity: 'spam',
      reason: 'Automatically removed: repeated-character gibberish detected.',
      flaggedTerms: ['repeated-chars'],
    };
  }

  return { allowed: true, flaggedTerms: [] };
}
