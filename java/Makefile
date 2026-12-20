.PHONY: test clean

SRC = src/org/xulang/xun/Xun.java
TEST = test/org/xulang/xun/XunTest.java
OUT = build

test: $(OUT)/org/xulang/xun/Xun.class $(OUT)/org/xulang/xun/XunTest.class
	java -cp $(OUT) org.xulang.xun.XunTest ..

$(OUT)/org/xulang/xun/Xun.class: $(SRC)
	mkdir -p $(OUT)
	javac -d $(OUT) $(SRC)

$(OUT)/org/xulang/xun/XunTest.class: $(TEST) $(OUT)/org/xulang/xun/Xun.class
	javac -cp $(OUT) -d $(OUT) $(TEST)

clean:
	rm -rf $(OUT)
