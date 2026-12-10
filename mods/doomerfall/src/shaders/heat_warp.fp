// Heat shimmer on the world: where the heat buffer (HeatBuf) holds heat, each pixel reads the scene from a slightly
// shifted place. The shift is smooth noise drifting upward like rising hot air. Ripples keep their full size at any
// heat (smaller ones do not show); weak heat shows as a shorter plume and, below 30% visible, as drifting patches that
// cover uCoverage of the hot air.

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
	float m = texture(HeatBuf, TexCoord).r;
	if (m < 0.01)
	{
		FragColor = texture(InputTexture, TexCoord);
		return;
	}
	vec2 q = TexCoord * vec2(aspect, 1.0);
	float t = InputTime;
	vec2 p = q * 55.0;                         // ripples about 1/55 of the screen height
	vec2 rise = vec2(0.0, t * 3.0);
	vec2 n = vec2(vnoise(p - rise + vec2(0.0, 17.0)) + 0.5 * vnoise(p * 2.1 - rise * 1.7 + vec2(5.0, 3.0)),
	              vnoise(p - rise + vec2(31.0, 0.0)) + 0.5 * vnoise(p * 2.1 - rise * 1.7 + vec2(11.0, 7.0)));
	float cover = 1.0;
	if (uCoverage < 0.999)
	{
		float c = vnoise(q * 6.0 - vec2(0.0, t * 0.6)) * 0.5 + 0.5;
		cover = smoothstep(1.0 - uCoverage - 0.12, 1.0 - uCoverage + 0.12, c);
	}
	float amp = uShiftPx / 720.0;              // px at 720p -> texture heights, so it scales with resolution
	vec2 shift = n * 0.75 * amp * smoothstep(0.01, 0.25, m) * cover;
	FragColor = texture(InputTexture, TexCoord + shift / vec2(aspect, 1.0));
}
