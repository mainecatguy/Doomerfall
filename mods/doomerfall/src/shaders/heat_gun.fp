// Heat shimmer on the gun itself, after the weapon is drawn: the same rising ripples, weaker, over the upper part of
// the weapon sprite's rectangle (uBox: x0, top, x1, bottom; y up). Without metal masks the hand at the bottom of the
// sprite is kept out by fading toward the bottom (card follow-up: the metal-mask weapon area).

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float vnoise(vec2 p)
{
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y) * 2.0 - 1.0;
}

void main()
{
	vec2 res = vec2(textureSize(InputTexture, 0));
	float aspect = res.x / res.y;
	vec2 uv = TexCoord;
	float x0 = uBox.x, top = uBox.y, x1 = uBox.z, bottom = uBox.w;
	float hgt = max(top - bottom, 1e-4);
	float inX = smoothstep(x0, x0 + 0.15 * (x1 - x0), uv.x) * (1.0 - smoothstep(x1 - 0.15 * (x1 - x0), x1, uv.x));
	float inY = smoothstep(bottom + 0.35 * hgt, bottom + 0.75 * hgt, uv.y) * (1.0 - smoothstep(top, top + 0.02, uv.y));
	float w = inX * inY;
	if (w < 0.01)
	{
		FragColor = texture(InputTexture, uv);
		return;
	}
	vec2 q = uv * vec2(aspect, 1.0);
	float t = InputTime;
	vec2 p = q * 55.0;
	vec2 rise = vec2(0.0, t * 3.0);
	vec2 n = vec2(vnoise(p - rise + vec2(0.0, 17.0)) + 0.5 * vnoise(p * 2.1 - rise * 1.7 + vec2(5.0, 3.0)),
	              vnoise(p - rise + vec2(31.0, 0.0)) + 0.5 * vnoise(p * 2.1 - rise * 1.7 + vec2(11.0, 7.0)));
	float cover = 1.0;
	if (uCoverage < 0.999)
	{
		float c = vnoise(q * 6.0 - vec2(0.0, t * 0.6)) * 0.5 + 0.5;
		cover = smoothstep(1.0 - uCoverage - 0.12, 1.0 - uCoverage + 0.12, c);
	}
	vec2 shift = n * 0.75 * (uShiftPx / 720.0) * w * cover;
	FragColor = texture(InputTexture, uv + shift / vec2(aspect, 1.0));
}
