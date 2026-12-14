# Fast travel once ended in the overworld instead of the destination town

Priority: medium
Feature: Fast travel
Summary: Verdict: unverified.

One run with the old build ended in the overworld instead of the destination town. In run baseslow (destination conversion slowed 40 s), Doom logged DDTRAVEL to DDOVER01 and never converted Aldingford. Daggerfall had placed the player at 7677542,11255808 facing 0, not 7684096,11249254 facing 90 as in another run. With the new build both placements reached the town map (DDT07073); cause unknown, maybe timing. Evidence: review/fasttravel-hold-base/run/log-baseslow.txt. Could break: player stranded in the overworld after fast travel. Confidence: low; seen once. Source: 20261212-130927-r1-fasttravel.
