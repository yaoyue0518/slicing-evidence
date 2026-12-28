class Quote {
    @Nullable Integer rate = 10;
    void run(boolean vip, int n) {
        int p = rate;
        if (vip) p = 8;
        for (int i=1; i<=n; ++i) {
            int y = p + i;
            emit(y);
        }
    }

    // Lines 1-10 follow Figure 1. The annotation has no runtime behavior.
    @interface Nullable {}
    private final java.util.List<Integer> output = new java.util.ArrayList<>();

    void emit(int y) {
        output.add(y);
    }

    static java.util.List<Integer> observe(boolean vip, int n) {
        if (n < 1 || n > 100) throw new IllegalArgumentException("n must be in 1..100");
        Quote quote = new Quote();
        quote.run(vip, n);
        return quote.output;
    }

    public static void main(String[] args) {
        if (args.length == 1 && "--all".equals(args[0])) {
            for (boolean vip : new boolean[] {false, true}) {
                for (int n = 1; n <= 100; n++) {
                    System.out.println(vip + "\t" + n + "\t" + observe(vip, n));
                }
            }
        } else if (args.length == 2 && ("true".equals(args[0]) || "false".equals(args[0]))) {
            System.out.println(observe(Boolean.parseBoolean(args[0]), Integer.parseInt(args[1])));
        } else {
            throw new IllegalArgumentException("usage: java Quote.java {true|false} N | --all");
        }
    }
}
