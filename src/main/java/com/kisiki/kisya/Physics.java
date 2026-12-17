package com.kisiki.kisya;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;

import java.util.Map;
import java.util.WeakHashMap;

/** Простая инерция: цепочки пружин для волос и плаща, маятник для компаса. Считается только на клиенте. */
final class Physics {
    private static final Map<Player, Physics> ALL = new WeakHashMap<>();
    private static final Physics REST = new Physics();
    private static final int N = 4;

    // [звено] смещение вбок (x) и назад (z), в пикселях модели
    final Chain hairX = new Chain(), hairZ = new Chain(), capeX = new Chain(), capeZ = new Chain();
    final Swing pitch = new Swing(), roll = new Swing();
    private float lastForward, lastSide;

    static final class Chain {
        final float[] pos = new float[N], old = new float[N], vel = new float[N];

        void tick(float target) {
            for (int i = 0; i < N; i++) {
                old[i] = pos[i];
                float t = target * (float) Math.pow((i + 1) / (double) N, 1.3);
                vel[i] = vel[i] * 0.76f + (t - pos[i]) * (0.2f - 0.03f * i);
                pos[i] = Mth.clamp(pos[i] + vel[i], -9f, 9f);
            }
        }

        /** depth: 0 у крепления, 1 на кончике. */
        float at(float depth, float partial) {
            float f = Mth.clamp(depth, 0f, 1f) * N;
            int k = Math.min(N - 1, (int) f);
            float a = k == 0 ? 0f : Mth.lerp(partial, old[k - 1], pos[k - 1]);
            float b = Mth.lerp(partial, old[k], pos[k]);
            return a + (b - a) * (f - k);
        }
    }

    static final class Swing {
        float angle, old, vel;

        void tick(float push) {
            old = angle;
            vel = vel * 0.88f - angle * 0.16f + push;
            angle = Mth.clamp(angle + vel, -0.9f, 0.9f);
        }

        float at(float partial) {
            return Mth.lerp(partial, old, angle);
        }
    }

    static Physics of(Player player) {
        return ALL.getOrDefault(player, REST);
    }

    static void tick(Player p) {
        ALL.computeIfAbsent(p, k -> new Physics()).update(p);
    }

    private void update(Player p) {
        double dx = p.getX() - p.xo;
        double dz = p.getZ() - p.zo;
        float dy = (float) (p.getY() - p.yo);
        if (dx * dx + dz * dz + dy * dy > 16) { // телепорт
            dx = 0;
            dz = 0;
            dy = 0;
        }
        float yaw = p.yBodyRot * Mth.DEG_TO_RAD;
        float forward = (float) (-Mth.sin(yaw) * dx + Mth.cos(yaw) * dz);
        float side = (float) (-Mth.cos(yaw) * dx - Mth.sin(yaw) * dz); // вправо
        float turn = Mth.clamp(Mth.wrapDegrees(p.yBodyRot - p.yBodyRotO), -30f, 30f);
        float fall = p.onGround() ? 0f : Math.max(0f, -dy);
        float breeze = Mth.sin(p.tickCount * 0.09f) * 0.25f + 0.25f;
        float back = Math.max(0f, forward);
        float sway = side * 12f - turn * 0.1f;

        hairZ.tick(Math.min(7f, back * 18f + fall * 8f + breeze * 0.6f));
        hairX.tick(Mth.clamp(sway * 0.8f, -4f, 4f));
        capeZ.tick(Math.min(8.5f, back * 28f + fall * 12f + breeze));
        capeX.tick(Mth.clamp(sway, -5f, 5f));

        float step = Mth.sin(p.walkAnimation.position() * 0.66f) * Math.min(1f, p.walkAnimation.speed());
        pitch.tick((forward - lastForward) * -0.9f + step * 0.035f - fall * 0.05f);
        roll.tick((side - lastSide) * 0.9f + turn * 0.004f + step * 0.025f);
        lastForward = forward;
        lastSide = side;
    }
}
